"""How far each model's Mafia win share could move by chance.

    python analysis/win_ranges.py games/

Written for this repository: the narration says that with about sixty games each "any of these bars could sit
ten or twelve points higher or lower", and no other script printed that. For each model this prints its Mafia
record and a 95% range two ways: the normal approximation (share plus or minus 1.96 standard errors) and a
bootstrap over its own Mafia games (5,000 resamples, fixed seed).
"""
import glob, json, math, random, sys
from pathlib import Path

G = [json.loads(Path(f).read_text(encoding="utf-8")) for f in sorted(glob.glob(str(Path(sys.argv[1]) / "game_*.json")))]
G = [g for g in G if "roles" in g]
ids = list(G[0]["roles"])
rng = random.Random(11)
rows = []
for m in ids:
    res = [g["winner"] == "mafia" for g in G if g["roles"][m] == "mafia"]
    n, w = len(res), sum(res)
    p = w / n
    half = 1.96 * math.sqrt(p * (1 - p) / n)
    boot = sorted(sum(rng.choice(res) for _ in res) / n for _ in range(5000))
    rows.append((p, m, w, n, half, boot[124], boot[4874]))
print(f"{'model':9} {'record':>8} {'share':>6} {'+/- (normal)':>13} {'bootstrap 95%':>16}")
for p, m, w, n, half, lo, hi in sorted(rows, reverse=True):
    print(f"{m:9} {w:>3}/{n:<4} {p:6.0%} {100 * half:10.1f} pts {lo:7.0%} to {hi:4.0%}")
