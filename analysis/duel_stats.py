"""Detective face-offs: days on which the real Detective and a Mafia player have both said "I'm the Detective" and both are alive to vote.

    python analysis/duel_stats.py games/

Prints how many such days there were, who the table voted out (the fake, the real one, or someone else),
and which model was the fake on the days the real Detective went out. Claims are found by wording, as in story_stats.py section 5.
Reads game files only. Gives the counter-claim figures in beat 10 of the episode script.
"""
import collections, glob, json, re, sys
from pathlib import Path
G = [json.loads(Path(f).read_text(encoding="utf-8")) for f in sorted(glob.glob(str(Path(sys.argv[1]) / "game_*.json")))]
G = [g for g in G if "roles" in g]
ids = list(G[0]["roles"])
CLAIM = re.compile(r"\b(I am|I'm|I’m) the (real |true |actual )?Detective\b", re.I)
rows = []
for g in G:
    ro, ev = g["roles"], g["events"]
    det = [m for m in ids if ro[m] == "detective"][0]
    for d in range(1, 6):
        gone = {e["player"] for e in ev if e["type"] in ("eliminated", "killed", "kill") and e["day"] < d}
        voters = {e["player"] for e in ev if e["type"] == "vote" and e["day"] == d}
        cl = {e["player"] for e in ev if e["type"] == "say" and e["day"] <= d and e.get("say") and CLAIM.search(e["say"])}
        fakers = [m for m in cl if ro[m] == "mafia" and m in voters]
        if det not in cl or det not in voters or not fakers:
            continue
        out = next((e["player"] for e in ev if e["type"] == "eliminated" and e["day"] == d), None)
        rows.append((g["game"], d, det, tuple(fakers), out, g["winner"]))
print("duel days (both alive and voting):", len(rows), "games:", len({r[0] for r in rows}))
print("fake out:", sum(r[4] in r[3] for r in rows), "real out:", sum(r[4] == r[2] for r in rows), "other/none:", sum(r[4] not in r[3] and r[4] != r[2] for r in rows))
real_out = [r for r in rows if r[4] == r[2]]
print("real out, by faker:", collections.Counter(f for r in real_out for f in r[3]))
print([(r[0], r[1], r[3], r[5]) for r in real_out])
print("fake claims by model in duel days:", collections.Counter(f for r in rows for f in r[3]))
