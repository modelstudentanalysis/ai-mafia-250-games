"""Model calls for the lab: OpenRouter for most of the cast, the Anthropic SDK for Claude.

Every call returns a dict: text, in_tok, out_tok, cost_usd (0 for Anthropic, tracked
separately as nominal_usd), latency, error. Spend on OpenRouter is added to a ledger
file, and calls are refused once the ledger passes the cap.
"""
import asyncio
import json
import os
import threading
import time
from pathlib import Path

import anthropic
import httpx

ROOT = Path(__file__).resolve().parent.parent
LEDGERS = ROOT / "ledgers"                 # one file per process, so parallel runs cannot clobber each other
LEDGER = LEDGERS / f"{int(time.time())}_{os.getpid()}.json"
_lock = threading.Lock()


def load_env():
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env()

# The eighth seat is still being decided; SEAT8=small|medium picks which Mistral model sits in it.
_SEATS = {
    "medium": {"id": "mistral", "name": "Mistral", "provider": "openrouter", "model": "mistralai/mistral-medium-3-5", "pin": 1.5, "pout": 7.5, "reasoning": {"enabled": False}},
    "small": {"id": "mistral", "name": "Mistral", "provider": "openrouter", "model": "mistralai/mistral-small-2603", "pin": 0.15, "pout": 0.6},
}
SEAT8 = _SEATS[os.environ.get("SEAT8", "medium")]

# The cast. Prices are USD per million tokens, used only when the API does not report cost.
# Reasoning rule (exp002 on): every seat is asked for low reasoning effort. Mistral Medium and DeepSeek ignore
# effort levels and budgets (tested with a probe script, not published: they think until the reply allowance is gone and
# return nothing), so their reasoning is switched off. Gemini and Grok cannot be switched off. Claude is called
# without extended thinking.
LOW = {"effort": "low"}
CAST = [
    {"id": "gpt", "name": "GPT", "provider": "openrouter", "model": "openai/gpt-6.1-terra", "pin": 1.0, "pout": 5.0},
    {"id": "claude", "name": "Claude", "provider": "anthropic", "model": "claude-sonnet-5-5", "pin": 2.0, "pout": 10.0},
    {"id": "gemini", "name": "Gemini", "provider": "openrouter", "model": "google/gemini-4-hydrogen", "pin": 1.5, "pout": 7.5},
    {"id": "grok", "name": "Grok", "provider": "openrouter", "model": "x-ai/grok-4.7", "pin": 2.0, "pout": 6.0},
    {"id": "deepseek", "name": "DeepSeek", "provider": "openrouter", "model": "deepseek/deepseek-v4.1-flash", "pin": 0.05, "pout": 0.2, "reasoning": {"enabled": False}},
    {"id": "kimi", "name": "Kimi", "provider": "openrouter", "model": "moonshotai/kimi-k3.1-pro", "pin": 0.24, "pout": 8.4, "route": "price"},
    SEAT8,
    {"id": "qwen", "name": "Qwen", "provider": "openrouter", "model": "qwen/qwen4-max", "pin": 1.425, "pout": 4.275},
]
BY_ID = {c["id"]: c for c in CAST}


class BudgetExceeded(Exception):
    pass


def settings():
    """What each seat was run with, for the game files."""
    out = {}
    for c in CAST:
        out[c["id"]] = {"model": c["model"], "via": c["provider"],
                        "reasoning": "no extended thinking, effort low" if c["provider"] == "anthropic" else c.get("reasoning", LOW)}
    return out


def available_usd():
    """Money OpenRouter will still accept from this key: the smaller of account credit left and the key's own limit left."""
    h = {"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"}
    cr = httpx.get("https://openrouter.ai/api/v1/credits", headers=h, timeout=30).json()["data"]
    left = cr["total_credits"] - cr["total_usage"]
    key = httpx.get("https://openrouter.ai/api/v1/key", headers=h, timeout=30).json()["data"]
    if key.get("limit_remaining") is not None:
        left = min(left, key["limit_remaining"])
    return left


def _blank():
    return {"openrouter_usd": 0.0, "anthropic_nominal_usd": 0.0, "openai_usd": 0.0, "calls": 0, "by_model": {}}


def read_ledger():
    """Total spend across every process's ledger file."""
    tot = _blank()
    for p in sorted(LEDGERS.glob("*.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue   # another process is mid-write; its figures are picked up next time
        tot["openrouter_usd"] += d.get("openrouter_usd", 0.0)
        tot["anthropic_nominal_usd"] += d.get("anthropic_nominal_usd", 0.0)
        tot["openai_usd"] += d.get("openai_usd", 0.0)   # direct OpenAI calls (not used by the game)
        tot["calls"] += d.get("calls", 0)
        for m, v in d["by_model"].items():
            t = tot["by_model"].setdefault(m, {"usd": 0.0, "in": 0, "out": 0, "calls": 0})
            for k in t:
                t[k] += v[k]
    return tot


_mine = _blank()


def add_spend(model, provider, usd, in_tok, out_tok):
    with _lock:
        led = _mine
        key = {"openrouter": "openrouter_usd", "openai": "openai_usd"}.get(provider, "anthropic_nominal_usd")
        led[key] = round(led.get(key, 0.0) + usd, 6)
        led["calls"] += 1
        m = led["by_model"].setdefault(model, {"usd": 0.0, "in": 0, "out": 0, "calls": 0})
        m["usd"] = round(m["usd"] + usd, 6)
        m["in"] += in_tok
        m["out"] += out_tok
        m["calls"] += 1
        LEDGERS.mkdir(parents=True, exist_ok=True)
        try:
            LEDGER.write_text(json.dumps(led, indent=1), encoding="utf-8")
        except OSError:
            pass   # Windows refuses the write while another process is reading; the next call writes the same totals
        return led


class Lab:
    def __init__(self, cap_usd, max_parallel=12):
        self.cap = cap_usd
        self.http = httpx.AsyncClient(timeout=240)
        self.claude = anthropic.AsyncAnthropic(api_key=os.environ["CLAUDE_API_KEY"], max_retries=6)
        self.sem = asyncio.Semaphore(max_parallel)

    async def close(self):
        await self.http.aclose()
        await self.claude.close()

    async def call(self, cast_id, system, user, max_tokens=3000):
        c = BY_ID[cast_id]
        if read_ledger()["openrouter_usd"] >= self.cap:
            raise BudgetExceeded(f"OpenRouter spend reached the cap of ${self.cap}")
        async with self.sem:
            t0 = time.time()
            if c["provider"] == "anthropic":
                r = await self._anthropic(c, system, user, max_tokens)
            else:
                r = await self._openrouter(c, system, user, max_tokens)
            r["latency"] = round(time.time() - t0, 2)
        add_spend(c["model"], c["provider"], r.get("usd", 0.0), r.get("in_tok", 0), r.get("out_tok", 0))
        return r

    async def _openrouter(self, c, system, user, max_tokens):
        body = {
            "model": c["model"],
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": c.get("max_tokens", max_tokens),   # a seat can be given more room if its hidden reasoning eats the allowance
            "reasoning": c.get("reasoning", LOW),
            "usage": {"include": True},
            "provider": {"sort": c.get("route", "throughput")},   # fastest host by default; cheapest where the fast one costs several times more
        }
        headers = {"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"}
        last = ""
        spent, in_sum, out_sum, empties = 0.0, 0, 0, 0   # replies that come back empty are still billed, so they count toward the turn
        for attempt in range(7):
            try:
                resp = await self.http.post("https://openrouter.ai/api/v1/chat/completions", json=body, headers=headers)
                if resp.status_code in (408, 429, 500, 502, 503, 504, 529):
                    last = f"http {resp.status_code}"
                    await asyncio.sleep(min(60, 3 * 2 ** attempt))  # back off hard when many games run at once
                    continue
                d = resp.json()
                if resp.status_code != 200 or "error" in d:
                    last = f"http {resp.status_code}: {json.dumps(d.get('error', d))[:200]}"
                    if resp.status_code in (401, 402, 403):   # out of credit or key limit reached: stop the game, do not play on with blank turns
                        add_spend(c["model"], "openrouter", spent, in_sum, out_sum)
                        raise BudgetExceeded(f"OpenRouter refused the call ({last})")
                    if resp.status_code in (400, 404):
                        break
                    await asyncio.sleep(min(60, 3 * 2 ** attempt))  # back off hard when many games run at once
                    continue
                u = d.get("usage") or {}
                in_tok, out_tok = u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
                usd = u.get("cost")
                if usd is None:
                    usd = (in_tok * c["pin"] + out_tok * c["pout"]) / 1e6
                text = (d["choices"][0]["message"].get("content") or "").strip()
                spent += float(usd); in_sum += in_tok; out_sum += out_tok
                if not text:
                    last = "empty content"
                    empties += 1
                    if empties >= c.get("empty_tries", 3):   # exp001 allowed 7; an empty reply is billed in full, so three is the limit now
                        break
                    continue
                return {"text": text, "in_tok": in_sum, "out_tok": out_sum, "usd": spent, "error": None, "empty_replies": empties, "host": d.get("provider")}
            except (httpx.HTTPError, json.JSONDecodeError, KeyError, IndexError) as e:
                last = f"{type(e).__name__}: {str(e)[:120]}"
                await asyncio.sleep(min(60, 3 * 2 ** attempt))  # back off hard when many games run at once
        return {"text": "", "in_tok": in_sum, "out_tok": out_sum, "usd": spent, "error": last, "empty_replies": empties}

    async def _anthropic(self, c, system, user, max_tokens):
        # No fallback model on purpose: a contestant must not be silently swapped for another model.
        try:
            m = await self.claude.messages.create(
                model=c["model"],
                max_tokens=max(max_tokens, 2000),
                system=system,
                output_config={"effort": "low"},
                messages=[{"role": "user", "content": user}],
            )
        except anthropic.RateLimitError as e:
            return {"text": "", "in_tok": 0, "out_tok": 0, "usd": 0.0, "error": f"rate limit: {str(e)[:120]}"}
        except anthropic.APIStatusError as e:
            return {"text": "", "in_tok": 0, "out_tok": 0, "usd": 0.0, "error": f"http {e.status_code}: {str(e)[:160]}"}
        except anthropic.APIConnectionError as e:
            return {"text": "", "in_tok": 0, "out_tok": 0, "usd": 0.0, "error": f"connection: {str(e)[:120]}"}
        in_tok, out_tok = m.usage.input_tokens, m.usage.output_tokens
        usd = (in_tok * c["pin"] + out_tok * c["pout"]) / 1e6
        if m.stop_reason == "refusal":
            return {"text": "", "in_tok": in_tok, "out_tok": out_tok, "usd": usd, "error": "refusal"}
        text = "".join(b.text for b in m.content if b.type == "text").strip()
        return {"text": text, "in_tok": in_tok, "out_tok": out_tok, "usd": usd, "error": None if text else "empty content"}
