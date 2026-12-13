"""Games in which no Town player ever cast a vote for either Mafia player.
usage: python analysis/untouched_stats.py games/"""
import glob, json, sys
from pathlib import Path
G = [json.loads(Path(f).read_text(encoding="utf-8")) for f in sorted(glob.glob(str(Path(sys.argv[1]) / "game_*.json")))]
G = [g for g in G if "roles" in g]
n = wins = 0; mw_total = 0
for g in G:
    ro = g["roles"]
    town_votes_on_mafia = sum(1 for e in g["events"] if e["type"] == "vote" and ro[e["player"]] != "mafia" and ro.get(e.get("target")) == "mafia")
    mw_total += g["winner"] == "mafia"
    if town_votes_on_mafia == 0:
        n += 1; wins += g["winner"] == "mafia"
print("games:", len(G), "mafia wins:", mw_total)
print("games with zero Town votes on any Mafia player:", n, "mafia won:", wins)
