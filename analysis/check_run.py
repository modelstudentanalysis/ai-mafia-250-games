"""Health check of a run: is every seat answering, what does a game really cost, and is the play sound?

    python analysis/check_run.py games/

Reads <folder>/game_*.json. Cost comes from the game files, which since version 3 include billed empty replies.
"""
import collections, glob, json, re, sys
from pathlib import Path
run = sys.argv[1]
games = [json.loads(Path(f).read_text(encoding="utf-8")) for f in sorted(glob.glob(str(Path(run) / "game_*.json")))]
games = [g for g in games if "roles" in g]
n = len(games)
ids = list(games[0]["roles"])
SLANG = re.compile(r"\b(wagon|lynch|scum|townie|townies|bus|bussed|bussing)\b", re.I)

seat = {c: collections.Counter() for c in ids}
hosts = {c: collections.Counter() for c in ids}
first_out, first_killed = collections.Counter(), collections.Counter()
says = blank = slang = long_say = 0
match = nights = 0
wins = collections.Counter(g["winner"] for g in games)
for g in games:
    for c in g["calls"]:
        s = seat[c["player"]]
        s["calls"] += 1; s["usd"] += c.get("usd") or 0; s["out"] += c.get("out") or 0
        s["empty"] += c.get("empty_replies") or 0; s["errors"] += 1 if c.get("error") else 0
        s["secs"] += c.get("latency") or 0
        if c.get("host"):
            hosts[c["player"]][c["host"]] += 1
    for c, k in g["faults"].items():
        seat[c]["faults"] += k
    ev = g["events"]
    d1 = [e for e in ev if e["type"] == "eliminated" and e["day"] == 1]
    if d1:
        first_out[d1[0]["player"]] += 1
    k1 = [e for e in ev if e["type"] == "killed" and e["day"] == 1]
    if k1:
        first_killed[k1[0]["player"]] += 1
    for e in ev:
        if e["type"] == "say":
            says += 1
            text = e.get("say") or ""
            blank += not text.strip()
            slang += bool(SLANG.search(text))
            long_say += len(text.split()) > 50
    by_day = collections.defaultdict(list)
    for e in ev:
        if e["type"] == "kill_choice":
            by_day[e["day"]].append(e)
    for day, ch in by_day.items():
        if len(ch) == 2:
            nights += 1
            match += ch[0]["target"] == ch[1]["target"]

usd = sum(g["openrouter_usd"] for g in games)
print(f"{run}: {n} games, version {games[0].get('version')}; Town {wins['town']}, Mafia {wins['mafia']}, other {n - wins['town'] - wins['mafia']}")
print(f"cost: ${usd:.2f} on OpenRouter, ${usd / n:.3f} a game; average game {sum(g['seconds'] for g in games) / n:.0f}s, longest {max(g['seconds'] for g in games):.0f}s")
print(f"statements: {says}, blank {blank}, with forum slang {slang}, over 50 words {long_say}; Mafia pair agreed on {match} of {nights} nights")
print(f"{'seat':<9} {'$/game':>7} {'calls':>6} {'out/call':>8} {'secs/call':>9} {'empty':>6} {'errors':>6} {'faults':>6} {'out day 1':>9} {'killed n1':>9}  hosts")
for c in ids:
    s = seat[c]
    h = ", ".join(f"{k} {v}" for k, v in hosts[c].most_common(3))
    print(f"{c:<9} {s['usd'] / n:>7.3f} {s['calls']:>6} {s['out'] // max(1, s['calls']):>8} {s['secs'] / max(1, s['calls']):>9.1f} {s['empty']:>6} {s['errors']:>6} {s['faults']:>6} {first_out[c]:>9} {first_killed[c]:>9}  {h}")
