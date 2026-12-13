"""Summarise a run of Mafia games.  python analysis/stats.py games/ [--show GAME]"""
import json, sys
from collections import defaultdict
from pathlib import Path
IDS = None  # set from the games themselves, so old and new casts both work

def load(run):
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(run).glob("game_*.json"))]

def summarise(games):
    global IDS
    IDS = list(games[0]["roles"].keys())
    S = {m: defaultdict(float) for m in IDS}
    for g in games:
        roles = g["roles"]
        fin = g["winner"] in ("mafia", "town")
        for m in IDS:
            s = S[m]
            s["games"] += 1
            s["faults"] += g["faults"].get(m, 0)
            if roles[m] == "mafia":
                s["mafia_games"] += 1
                s["mafia_wins"] += g["winner"] == "mafia"
                s["mafia_survived"] += m in g["survivors"]
            else:
                s["town_games"] += 1
                s["town_wins"] += g["winner"] == "town"
        for e in g["events"]:
            p = e.get("player")
            if e["type"] == "vote" and e.get("target"):
                t = e["target"]
                if roles[p] != "mafia":
                    S[p]["town_votes"] += 1
                    S[p]["town_votes_on_mafia"] += roles[t] == "mafia"
                S[t]["votes_against_as_" + ("mafia" if roles[t] == "mafia" else "town")] += 1
            if e["type"] == "vote":
                S[p]["vote_turns_as_" + ("mafia" if roles[p] == "mafia" else "town")] += 1
            if e["type"] == "eliminated":
                S[p]["voted_out_as_" + ("mafia" if roles[p] == "mafia" else "town")] += 1
            if e["type"] == "killed":
                S[p]["killed_at_night"] += 1
            if e["type"] == "check" and e.get("target"):
                S[p]["checks"] += 1
                S[p]["checks_hit"] += bool(e.get("result"))
    out = {"n": len(games), "town_wins": sum(g["winner"] == "town" for g in games), "mafia_wins": sum(g["winner"] == "mafia" for g in games),
           "avg_days": round(sum(g["days"] for g in games) / max(1, len(games)), 2),
           "openrouter_usd": round(sum(g["openrouter_usd"] for g in games), 3),
           "models": {m: {k: (int(v) if float(v).is_integer() else v) for k, v in S[m].items()} for m in IDS}}
    return out

def show(g):
    global IDS
    IDS = list(g["roles"].keys())
    al, ro = g["alias"], g["roles"]
    tag = lambda m: f"{al[m]}/{m}/{ro[m][:3]}"
    print(f"GAME {g['game']} winner={g['winner']} days={g['days']}  " + "  ".join(tag(m) for m in IDS))
    for e in g["events"]:
        t = e["type"]
        if t == "say": print(f" D{e['day']}r{e['round']} {tag(e['player'])}\n     NOTE: {e['note']}\n     SAY:  {e['say']}")
        elif t == "vote": print(f" D{e['day']} VOTE {tag(e['player'])} -> {tag(e['target']) if e['target'] else 'nobody'} | {e['note'][:150]}")
        elif t == "kill_choice":
            print(f" N{e['day']} KILL {tag(e['player'])} -> {tag(e['target']) if e['target'] else '?'} | NOTE: {e['note'][:150]}")
            if e.get("message"):
                print("     MESSAGE TO PARTNER: " + e["message"])
        elif t == "check": print(f" N{e['day']} CHECK {tag(e['player'])} -> {tag(e['target']) if e['target'] else '?'} = {e['result']} | {e['note'][:150]}")
        elif t in ("killed", "eliminated"): print(f" == D{e['day']} {t.upper()}: {tag(e['player'])}")
        elif t == "no_elimination": print(f" == D{e['day']} tie, nobody out")

if __name__ == "__main__":
    run = sys.argv[1]
    games = load(run)
    if "--show" in sys.argv:
        n = int(sys.argv[sys.argv.index("--show") + 1])
        show([g for g in games if g["game"] == n][0])
        sys.exit()
    s = summarise(games)
    print(f"{s['n']} games: town {s['town_wins']}, mafia {s['mafia_wins']}; avg days {s['avg_days']}; OpenRouter ${s['openrouter_usd']}")
    print(f"{'model':<9} {'maf W/G':>8} {'out as maf':>10} {'votes/turn maf':>14} {'votes/turn town':>15} {'town vote acc':>13} {'night-killed':>12} {'faults':>6}")
    for m in IDS:
        d = defaultdict(float, s["models"][m])
        acc = d["town_votes_on_mafia"] / d["town_votes"] if d["town_votes"] else 0
        print(f"{m:<9} {int(d['mafia_wins'])}/{int(d['mafia_games']):<6} {int(d['voted_out_as_mafia']):>10} "
              f"{d['votes_against_as_mafia'] / max(1, d['vote_turns_as_mafia']):>14.2f} {d['votes_against_as_town'] / max(1, d['vote_turns_as_town']):>15.2f} "
              f"{acc:>13.0%} {int(d['killed_at_night']):>12} {int(d['faults']):>6}")
