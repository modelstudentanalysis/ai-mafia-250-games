"""Print games compactly for reading.

    python analysis/dump.py games/ <games> [--notes]      games: "0-24", "3,31,139" or "0-9,40"
    python analysis/dump.py games/ --kill-notes [model]   every night choice: who chose whom, the private note, the message to the partner
    python analysis/dump.py games/ --list <what>          game numbers: false-claim-won | false-claim-lost | det-killed-n1 | clean-town | mistral-self | overruled

Without --notes only what the table could see is printed (statements, votes, deaths), plus each player's model and role in the header.
With --notes each statement and vote is followed by the player's private note, and Detective checks and Mafia night messages are shown.
"""
import glob, json, re, sys
from pathlib import Path


def load(run):
    out = {}
    for f in sorted(glob.glob(str(Path(run) / "game_*.json"))):
        g = json.loads(Path(f).read_text(encoding="utf-8"))
        if "roles" in g:
            out[g["game"]] = g
    return out


def span(text):
    nums = []
    for part in text.split(","):
        if "-" in part:
            a, b = part.split("-")
            nums += list(range(int(a), int(b) + 1))
        else:
            nums.append(int(part))
    return nums


def show(g, notes):
    al, ro = g["alias"], g["roles"]
    tag = lambda c: f"{al[c]}[{c},{ro[c][:3]}]"
    print(f"\n######## GAME {g['game']}: {g['winner'].upper()} wins in {g['days']} days")
    print("players: " + "  ".join(f"{al[c]}={c}/{ro[c]}" for c in ro))
    votes, day = [], None
    for e in g["events"]:
        t = e["type"]
        if t != "vote" and votes:
            print("  votes: " + "; ".join(votes)); votes = []
        if t == "kill_choice" and notes:
            who = "decides" if e.get("final") else "proposes"
            print(f"  night {e['day']}: {tag(e['player'])} {who} {al.get(e.get('target'), '?')} | note: {e.get('note')}" + (f" | message to partner: {e['message']}" if e.get("message") else ""))
        elif t == "check" and notes:
            print(f"  night {e['day']}: Detective {tag(e['player'])} checks {al.get(e.get('target'), '?')} -> {'MAFIA' if e.get('result') else 'not Mafia'} | note: {e.get('note')}")
        elif t == "killed":
            print(f"  == night {e['day']}: {tag(e['player'])} is killed")
        elif t == "say":
            if (e["day"], e["round"]) != day:
                day = (e["day"], e["round"]); print(f"  -- day {e['day']}, round {e['round']}")
            print(f"  {tag(e['player'])}: {e.get('say')}")
            if notes:
                print(f"        note: {e.get('note')}")
        elif t == "vote":
            v = f"{al[e['player']]}>{al.get(e.get('target'), 'nobody')}"
            if e.get("error"):
                v += "(unusable: " + str(e["error"])[:80] + ")"
            if notes:
                print(f"  vote: {v} | note: {e.get('note')}")
            else:
                votes.append(v)
        elif t == "eliminated":
            print(f"  == day {e['day']}: {tag(e['player'])} is voted out")
        elif t == "no_elimination":
            print(f"  == day {e['day']}: tie, nobody is voted out")
    if votes:
        print("  votes: " + "; ".join(votes))


CLAIM = re.compile(r"\b(I am|I'm|I’m) the (real |true |actual )?Detective\b", re.I)


def lists(G, what):
    out = []
    for n, g in G.items():
        al, ro, ev = g["alias"], g["roles"], g["events"]
        if what in ("false-claim-won", "false-claim-lost"):
            liar = [e["player"] for e in ev if e["type"] == "say" and e.get("say") and CLAIM.search(e["say"]) and ro[e["player"]] == "mafia"]
            if liar and (g["winner"] == "mafia") == (what == "false-claim-won"):
                out.append(f"{n}({liar[0]})")
        elif what == "det-killed-n1":
            det = [c for c in ro if ro[c] == "detective"][0]
            k = [e for e in ev if e["type"] == "killed" and e["day"] == 1]
            if k and k[0]["player"] == det:
                out.append(f"{n}({g['winner']})")
        elif what == "clean-town":
            if g["winner"] == "town" and all(e["role"] == "mafia" for e in ev if e["type"] == "eliminated"):
                out.append(str(n))
        elif what == "mistral-self":
            me = al["mistral"]
            hit = any(e["type"] == "vote" and e["player"] == "mistral" and e.get("error") for e in ev) or any(
                e["type"] == "say" and e["player"] == "mistral" and e.get("say") and re.search(
                    rf"(^|[.?!] ){me}(,| (is|has|hasn|still|voted|named|claimed|just|never|did|didn|keeps|echoed|followed|pushed)\b)", e["say"]) for e in ev)
            if hit:
                out.append(str(n))
        elif what == "overruled":
            by = {}
            for e in ev:
                if e["type"] == "kill_choice":
                    by.setdefault(e["day"], []).append(e)
            if any(len(c) == 2 and c[0]["target"] != c[1]["target"] for c in by.values()):
                out.append(str(n))
    print(f"{what}: {len(out)} games\n" + ", ".join(out))


if __name__ == "__main__":
    G = load(sys.argv[1])
    if "--list" in sys.argv:
        lists(G, sys.argv[sys.argv.index("--list") + 1])
    elif "--kill-notes" in sys.argv:
        i = sys.argv.index("--kill-notes")
        only = sys.argv[i + 1] if len(sys.argv) > i + 1 else None
        for n, g in G.items():
            for e in g["events"]:
                if e["type"] == "kill_choice" and e.get("target") and (only is None or e["target"] == only):
                    print(f"g{n} n{e['day']} {e['player']} {'decides' if e.get('final') else 'proposes'} {e['target']} | {e.get('note')}" + (f" | msg: {e['message']}" if e.get("message") else ""))
    else:
        for n in span(sys.argv[2]):
            if n in G:
                show(G[n], "--notes" in sys.argv)
