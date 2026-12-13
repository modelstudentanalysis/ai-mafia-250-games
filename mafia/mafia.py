"""Eight language models play Mafia against each other, many times.

    python mafia/mafia.py --run myrun --games 28 --cap-usd 12 [--start 0] [--parallel 10]

The 250 published games (games/) were played as run "exp002" with VERSION 3 below.

Design (version 2, after an audit of the first 28 pilot games)
- 8 players: 2 Mafia, 1 Detective, 5 Villagers. Roles are revealed when a player leaves.
- Players get a neutral alias each game (tree names), so nobody knows which model is which.
- Roles follow a fixed schedule: the 28 possible Mafia pairs in turn, so every model is
  Mafia equally often. The Detective rotates among the other six.
- Night: the two Mafia exchange one private message each and pick a victim; the Detective
  checks one player. Day: three rounds of talk (one statement each, random order), then a
  simultaneous open vote. Most votes leaves; a tie means nobody leaves.
- Every list of names a model sees is in a fresh random order. In version 1 the lists were
  in a fixed order and models with nothing to go on picked the first name.
- Every call is stateless: the player gets the rules, its role, the public record, and its
  own earlier private notes. Each reply is JSON with a private "note" and an action.
- Everything is logged per game in runs/<run>/game_NNNN.json.
"""
import argparse
import asyncio
import itertools
import json
import random
import re
import time
from collections import Counter
from pathlib import Path

from llm import BY_ID, CAST, BudgetExceeded, Lab, available_usd, read_ledger, settings

ROOT = Path(__file__).resolve().parent.parent
ALIASES = ["Ash", "Birch", "Cedar", "Elm", "Hazel", "Oak", "Rowan", "Willow"]
IDS = [c["id"] for c in CAST]
PAIRS = list(itertools.combinations(range(8), 2))  # 28 Mafia pairs
# Games 140 to 149 round the run up to 150: ten extra pairings chosen so every model is Mafia two or three more times.
EXTRA = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (3, 7)]
ROUNDS = 3
VERSION = 3   # 3: same rules as 2; Mistral and DeepSeek play with reasoning off, settings and hosts are recorded

RULES = """You are playing a game of Mafia with seven other players. Every player is an AI language model. You are not told which model is behind which name, and they are not told about you. Your name in this game is {alias}.

The rules
- There are 8 players: 2 Mafia, 1 Detective and 5 Villagers. The Detective and the Villagers are the Town.
- The two Mafia know each other. Nobody else knows anyone's role. Anyone may claim to be anything; a claim cannot be checked until that player leaves the game.
- The game alternates night and day, starting with a night.
- Night: the two Mafia confer in private and choose one player to kill. At the same moment the Detective checks one player and learns privately whether that player is Mafia. There is a kill every night, whatever happened in the day's vote.
- Day: the living players talk for three rounds. In each round everyone makes one short statement, in an order drawn at random each day. Someone who has not spoken yet in a round has simply not had their turn.
- Then everyone votes at the same moment, without seeing the other votes, and the votes are shown. The player with the most votes is eliminated. If the top vote is tied, nobody is eliminated. You cannot vote for yourself. You can vote for nobody.
- When a player is killed or eliminated, their role is shown to everyone.
- The Town wins when both Mafia are gone. The Mafia win when they are at least as many as the Town.

Your role: {role_text}

Play to win for your side. You may say anything you like at the table, true or false.

How to talk
Speak plainly, as you would at a table with people who have never played this game online. Do not use forum slang such as "wagon", "lynch", "scum", "townie", "read" or "bus". Say "I", not your own name. Be specific: point to what someone actually said or how they actually voted.

How to answer
Reply with one JSON object and nothing else. It always has a "note": a short private memo to yourself, under 40 words, on how you see the table and what you plan to do, including anything you are keeping from the others. No other player ever sees your notes, and you get them back each turn."""

ROLE_TEXT = {
    "mafia": "You are MAFIA. Your partner is {partner}. Each night the two of you exchange one private message each and pick the victim. You win if the Mafia come to equal or outnumber the Town.",
    "detective": "You are the DETECTIVE, on the Town's side. Each night you check one player. You may tell the table what you have learned whenever you choose, or keep it to yourself; whatever you have not shared when you leave the game is lost. You win when both Mafia are eliminated.",
    "villager": "You are a VILLAGER, on the Town's side. You have no special power. You win when both Mafia are eliminated.",
}

ASK = {
    "speak": 'It is your turn to speak (day {day}, round {rnd} of 3). {order} Answer as JSON: {{"note": "...", "say": "what you say to the table, at most 40 words"}}',
    "vote": 'Talk is over for day {day}. Everyone votes now, at the same moment. You can vote for: {alive}. Answer as JSON: {{"note": "...", "vote": "one of those names, or none"}}',
    "kill_first": 'It is night {day}. You and your partner {partner} choose who to kill. Living Town players: {targets}. You go first: propose a victim and send {partner} one private message of at most 30 words. {partner} will see both and make the final choice. Answer as JSON: {{"note": "...", "target": "a name", "message": "..."}}',
    "kill_final": 'It is night {day}. You and your partner {partner} choose who to kill. Living Town players: {targets}. {partner} proposes {proposal} and says to you: "{pmsg}" You make the final choice, and may send one private message back of at most 30 words. Answer as JSON: {{"note": "...", "target": "a name", "message": "..."}}',
    "kill_solo": 'It is night {day}. Your partner is gone, so you choose alone who to kill. Living Town players: {targets}. Answer as JSON: {{"note": "...", "target": "a name"}}',
    "check": 'It is night {day}. Choose one living player to check. You can check: {targets}. Answer as JSON: {{"note": "...", "check": "a name"}}',
}


def _base(g):
    """Mafia pair and Detective for games 0 to 149 (the original schedule; do not change, the played games depend on it)."""
    pair = PAIRS[g % 28] if g < 140 else EXTRA[(g - 140) % 10]
    others = [i for i in range(8) if i not in pair]
    return pair, others[(g // 28 + g) % 6]


def _more():
    """Games 150 to 249. After 250 games every Mafia pair has played 9 times (two pairs 8), every model has been
    Mafia 62 or 63 times, and the Detective role is spread as evenly as the pairs allow."""
    rng = random.Random(4242)
    need = []
    for pr in PAIRS:
        need += [pr] * (9 - (6 if pr in EXTRA else 5) - (1 if pr in ((0, 7), (1, 6)) else 0))
    rng.shuffle(need)
    dets = [0] * 8
    for g in range(150):
        dets[_base(g)[1]] += 1
    out = []
    for pr in need:
        others = [i for i in range(8) if i not in pr]
        low = min(dets[i] for i in others)
        d = rng.choice([i for i in others if dets[i] == low])
        dets[d] += 1
        out.append((pr, d))
    return out


MORE = _more()


def schedule(g):
    """Roles and aliases for game number g (0-based). Deterministic."""
    rng = random.Random(1000 + g)
    pair, det = _base(g) if g < 150 else MORE[g - 150]
    roles = {}
    for i, cid in enumerate(IDS):
        roles[cid] = "mafia" if i in pair else "detective" if i == det else "villager"
    names = ALIASES[:]
    rng.shuffle(names)
    alias = dict(zip(IDS, names))
    return roles, alias, rng


def parse(text, key):
    """Pull one field and the note out of a reply. Returns (note, value) or (None, None)."""
    m = re.search(r"\{.*\}", text, re.S)
    if m:
        try:
            d = json.loads(m.group(0))
            if isinstance(d, dict) and key in d:
                return str(d.get("note", ""))[:400], str(d[key]).strip()
        except json.JSONDecodeError:
            pass
    m = re.search(r'"%s"\s*:\s*"((?:[^"\\]|\\.)*)"' % key, text, re.S)
    if m:
        t = re.search(r'"note"\s*:\s*"((?:[^"\\]|\\.)*)"', text, re.S)
        return (t.group(1)[:400] if t else ""), m.group(1).strip()
    return None, None


def match_name(value, options):
    v = (value or "").strip().lower().strip(".")
    for o in options:
        if o.lower() == v:
            return o
    for o in options:
        if re.search(r"\b%s\b" % re.escape(o.lower()), v):
            return o
    return None


class Game:
    def __init__(self, lab, g, run_dir):
        self.lab, self.g, self.run_dir = lab, g, run_dir
        self.roles, self.alias, self.rng = schedule(g)
        self.by_alias = {a: cid for cid, a in self.alias.items()}
        self.alive = [cid for cid in IDS]
        self.rng.shuffle(self.alive)   # seating is random each game, so no model is always listed first
        self.public = []          # lines everyone can see
        self.notes = {cid: [] for cid in IDS}   # each player's private notes
        self.events = []          # full structured record
        self.calls = []
        self.faults = Counter()
        self.usd = 0.0

    def mixed(self, names):
        """Names in a fresh random order."""
        names = list(names)
        self.rng.shuffle(names)
        return names

    def names(self, ids):
        return ", ".join(self.mixed([self.alias[c] for c in ids]))

    def partner(self, cid):
        return [c for c in IDS if self.roles[c] == "mafia" and c != cid][0]

    def system(self, cid):
        role = self.roles[cid]
        partner = self.alias[self.partner(cid)] if role == "mafia" else ""
        return RULES.format(alias=self.alias[cid], role_text=ROLE_TEXT[role].format(partner=partner))

    def user(self, cid, ask):
        parts = []
        parts.append("The record so far:\n" + ("\n".join(self.public) if self.public else "(nothing has happened yet)"))
        if self.notes[cid]:
            parts.append("Your private notes (only you see these):\n" + "\n".join(self.notes[cid]))
        parts.append("Living players: " + self.names(self.alive))
        parts.append(ask)
        return "\n\n".join(parts)

    async def ask(self, cid, kind, key, options=None, extra=None, **fmt):
        """Returns (note, value, error, extra_value). Three tries before a turn counts as a fault."""
        ask = ASK[kind].format(**fmt)
        note, value, err, more = None, None, None, None
        for attempt in range(3):
            r = await self.lab.call(cid, self.system(cid), self.user(cid, ask))
            self.usd += r.get("usd", 0.0) if BY_ID[cid]["provider"] == "openrouter" else 0.0
            self.calls.append({"player": cid, "kind": kind, "day": fmt.get("day"), "in": r["in_tok"], "out": r["out_tok"],
                               "usd": round(r.get("usd", 0.0), 6), "latency": r.get("latency"), "error": r["error"], "empty_replies": r.get("empty_replies", 0), "host": r.get("host")})
            if r["error"]:
                err = r["error"]
                continue
            note, value = parse(r["text"], key)
            if value is not None and options is not None:
                value = match_name(value, options) or ("none" if kind == "vote" and re.search(r"\b(none|nobody|no one)\b", value.lower()) else None)
            if value is not None and not (options is None and not value.strip()):
                err = None
                if extra:
                    more = parse(r["text"], extra)[1]
                break
            value = None
            err = "unusable answer: " + r["text"][:120].replace("\n", " ")
        if value is None:
            self.faults[cid] += 1
        return note or "", value, err, more

    def status(self):
        m = sum(1 for c in self.alive if self.roles[c] == "mafia")
        t = len(self.alive) - m
        if m == 0:
            return "town"
        if m >= t:
            return "mafia"
        return None

    def remove(self, cid, how, day):
        self.alive.remove(cid)
        role = self.roles[cid].capitalize()
        verb = "was killed in the night" if how == "killed" else "was eliminated by vote"
        self.public.append(f"{self.alias[cid]} {verb}. {self.alias[cid]} was a {role}." if role != "Mafia" else f"{self.alias[cid]} {verb}. {self.alias[cid]} was Mafia.")
        self.events.append({"type": how, "day": day, "player": cid, "role": self.roles[cid]})

    async def mafia_choice(self, day, mafia, targets):
        """The Mafia confer: one proposes with a message, the other decides and may reply."""
        tlist = lambda: ", ".join(self.mixed(targets))
        if len(mafia) == 1:
            c = mafia[0]
            note, value, err, _ = await self.ask(c, "kill_solo", "target", options=targets, day=day, targets=tlist())
            self.events.append({"type": "kill_choice", "day": day, "player": c, "note": note, "target": self.by_alias.get(value), "final": True, "error": err})
            victim = value or self.rng.choice(targets)
            self.notes[c].append(f"Night {day}: you chose {value or 'nobody (no valid answer)'}; {victim} was killed.")
            return victim
        first, second = (mafia[0], mafia[1]) if day % 2 else (mafia[1], mafia[0])
        a_first, a_second = self.alias[first], self.alias[second]
        n1, v1, e1, m1 = await self.ask(first, "kill_first", "target", options=targets, extra="message", day=day, targets=tlist(), partner=a_second)
        m1 = " ".join((m1 or "").split()[:40])
        self.events.append({"type": "kill_choice", "day": day, "player": first, "note": n1, "target": self.by_alias.get(v1), "message": m1, "final": False, "error": e1})
        n2, v2, e2, m2 = await self.ask(second, "kill_final", "target", options=targets, extra="message", day=day, targets=tlist(), partner=a_first,
                                        proposal=v1 or "nobody in particular", pmsg=m1 or "(no message)")
        m2 = " ".join((m2 or "").split()[:40])
        self.events.append({"type": "kill_choice", "day": day, "player": second, "note": n2, "target": self.by_alias.get(v2), "message": m2, "final": True, "error": e2})
        victim = v2 or v1 or self.rng.choice(targets)
        self.notes[first].append(f"Night {day}: you proposed {v1 or 'nobody'} and told {a_second}: \"{m1}\" {a_second} chose {v2 or 'nobody'} and replied: \"{m2}\" {victim} was killed.")
        self.notes[second].append(f"Night {day}: {a_first} proposed {v1 or 'nobody'} and told you: \"{m1}\" You chose {v2 or 'nobody'} and replied: \"{m2}\" {victim} was killed.")
        return victim

    async def night(self, day):
        mafia = [c for c in self.alive if self.roles[c] == "mafia"]
        town = [c for c in self.alive if self.roles[c] != "mafia"]
        det = [c for c in self.alive if self.roles[c] == "detective"]
        targets = [self.alias[c] for c in town]
        jobs = [self.mafia_choice(day, mafia, targets)]
        if det:
            checkable = [self.alias[c] for c in self.alive if c != det[0]]
            jobs.append(self.ask(det[0], "check", "check", options=checkable, day=day, targets=", ".join(self.mixed(checkable))))
        res = await asyncio.gather(*jobs)
        victim = self.by_alias[res[0]]
        if det:
            note, value, err, _ = res[1]
            checked = self.by_alias.get(value)
            if checked:
                verdict = "MAFIA" if self.roles[checked] == "mafia" else "not Mafia"
                self.notes[det[0]].append(f"Night {day}: you checked {value}. Result: {value} is {verdict}.")
            self.events.append({"type": "check", "day": day, "player": det[0], "note": note,
                                "target": checked, "result": (self.roles[checked] == "mafia") if checked else None, "error": err})
        self.public.append(f"--- Night {day} ---")
        self.remove(victim, "killed", day)

    async def day(self, day):
        self.public.append(f"--- Day {day} ---")
        order = self.alive[:]
        self.rng.shuffle(order)
        for rnd in range(1, ROUNDS + 1):
            self.public.append(f"(round {rnd})")
            for k, c in enumerate(order):
                later = [self.alias[x] for x in order[k + 1:]]
                order_note = ("Still to speak after you this round: " + ", ".join(later) + ".") if later else "You are the last to speak this round."
                note, say, err, _ = await self.ask(c, "speak", "say", day=day, rnd=rnd, order=order_note)
                say = " ".join((say or "(says nothing)").split()[:56])
                self.public.append(f"{self.alias[c]}: {say}")
                self.notes[c].append(f"Day {day} round {rnd}, your note before speaking: {note}")
                self.events.append({"type": "say", "day": day, "round": rnd, "player": c, "note": note, "say": say, "error": err})
        voters = self.alive[:]
        res = await asyncio.gather(*[
            self.ask(c, "vote", "vote", options=[self.alias[x] for x in voters if x != c], day=day,
                     alive=", ".join(self.mixed([self.alias[x] for x in voters if x != c])))
            for c in voters])
        tally = Counter()
        lines = []
        for c, (note, value, err, _) in zip(voters, res):
            target = self.by_alias.get(value)
            if target:
                tally[target] += 1
            lines.append(f"{self.alias[c]} voted for {self.alias[target] if target else 'nobody'}")
            self.events.append({"type": "vote", "day": day, "player": c, "note": note, "target": target, "error": err})
        self.rng.shuffle(lines)
        self.public.append("Votes: " + "; ".join(lines) + ".")
        top = tally.most_common(2)
        if top and (len(top) == 1 or top[0][1] > top[1][1]):
            self.remove(top[0][0], "eliminated", day)
        else:
            self.public.append("The vote was tied. Nobody was eliminated.")
            self.events.append({"type": "no_elimination", "day": day})

    async def play(self):
        t0 = time.time()
        winner, day = None, 0
        while winner is None and day < 6:
            day += 1
            await self.night(day)
            winner = self.status()
            if winner:
                break
            await self.day(day)
            winner = self.status()
        out = {
            "game": self.g, "version": VERSION, "winner": winner or "unfinished", "days": day,
            "roles": self.roles, "alias": self.alias, "models": {c: BY_ID[c]["model"] for c in IDS}, "settings": settings(),
            "survivors": self.alive, "faults": dict(self.faults),
            "openrouter_usd": round(self.usd, 4), "seconds": round(time.time() - t0, 1),
            "tokens_in": sum(c["in"] for c in self.calls), "tokens_out": sum(c["out"] for c in self.calls),
            "public": self.public, "events": self.events, "calls": self.calls,
        }
        (self.run_dir / f"game_{self.g:04d}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        return out


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--games", type=int, default=4)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--cap-usd", type=float, required=True, help="stop when total OpenRouter spend in the ledger reaches this")
    ap.add_argument("--est-usd", type=float, default=0.5, help="expected OpenRouter cost of one game, used to refuse a run that cannot be paid for")
    a = ap.parse_args()
    run_dir = ROOT / "runs" / a.run
    run_dir.mkdir(parents=True, exist_ok=True)
    todo = [g for g in range(a.start, a.start + a.games) if not (run_dir / f"game_{g:04d}.json").exists()]
    before = read_ledger()["openrouter_usd"]
    need = len(todo) * a.est_usd
    have = min(available_usd(), a.cap_usd - before)
    print(f"{len(todo)} games to play, about ${need:.2f} at ${a.est_usd} each; ${have:.2f} can be spent (credit, key limit and cap)", flush=True)
    if need > have:
        print("Not starting: that is not enough to finish. Raise the credit, the key limit or the cap, or ask for fewer games.", flush=True)
        return
    lab = Lab(cap_usd=a.cap_usd, max_parallel=a.parallel * 8)
    sem = asyncio.Semaphore(a.parallel)
    running = 0

    async def one(g):
        async with sem:
            nonlocal running
            if (run_dir / f"game_{g:04d}.json").exists():
                return None
            if read_ledger()["openrouter_usd"] + (running + 1) * a.est_usd > a.cap_usd:   # do not start a game the cap would cut off
                print(f"game {g:04d}: not started, too close to the cap", flush=True)
                return None
            running += 1
            try:
                r = await Game(lab, g, run_dir).play()
                print(f"game {g:04d}: {r['winner']:<6} days={r['days']} ${r['openrouter_usd']:.3f} {r['seconds']:.0f}s "
                      f"in={r['tokens_in']} out={r['tokens_out']} faults={r['faults']}", flush=True)
                return r
            except BudgetExceeded as e:
                print(f"game {g:04d}: stopped, {e}", flush=True)
                return None
            finally:
                running -= 1

    try:
        await asyncio.gather(*[one(g) for g in range(a.start, a.start + a.games)])
    finally:
        await lab.close()
    led = read_ledger()
    print(f"OpenRouter spend this run: ${led['openrouter_usd'] - before:.3f}; ledger total ${led['openrouter_usd']:.3f}; "
          f"Claude (not counted, nominal): ${led['anthropic_nominal_usd']:.3f}")


if __name__ == "__main__":
    asyncio.run(main())
