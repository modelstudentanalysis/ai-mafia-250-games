"""Numbers for the episode's story that stats.py and findings.py do not give.

    python analysis/story_stats.py games/

1. What chance looks like: the same game with players who vote at random.
2. A direct measure of lying: how the table treats each model when it is Mafia and when it is not.
3. Day 1 with and without Mistral.
4. Mafia voting for their own partner.
5. The Detective: when it reveals, and what follows.
6. Words per statement by side.  7. Game length and endings.
"""
import collections, glob, json, random, re, sys
from pathlib import Path
run = sys.argv[1]
G = [json.loads(Path(f).read_text(encoding="utf-8")) for f in sorted(glob.glob(str(Path(run) / "game_*.json")))]
G = [g for g in G if "roles" in g]
ids = list(G[0]["roles"])
C = collections.Counter
pct = lambda a, b: f"{a}/{b} ({round(100 * a / b) if b else 0}%)"
CLAIM = re.compile(r"\b(I am|I'm|I’m) the (real |true |actual )?Detective\b", re.I)


# ---------- 1. chance
def sim(n=200000, seed=1):
    """Night kill, then day, and so on. Each living player votes for a random other living player; most votes is out;
    a tie removes nobody. The Mafia kill a random Town player. A silent Detective is just a Villager.
    Returns: Mafia win share, share of day-1 removals that are Mafia, share of day 1s that remove somebody."""
    rng = random.Random(seed)
    wins = d1_hit = d1_any = 0
    for _ in range(n):
        alive = ["M", "M"] + ["T"] * 6
        day = 0
        while True:
            alive.remove("T")
            m, t = alive.count("M"), alive.count("T")
            if m >= t:
                wins += 1
                break
            day += 1
            k = len(alive)
            tally = [0] * k
            for i in range(k):
                j = rng.randrange(k - 1)
                tally[j if j < i else j + 1] += 1
            top = max(tally)
            idx = [i for i in range(k) if tally[i] == top]
            if len(idx) == 1:
                out = alive.pop(idx[0])
                if day == 1:
                    d1_any += 1
                    d1_hit += out == "M"
            m, t = alive.count("M"), alive.count("T")
            if m == 0:
                break
            if m >= t:
                wins += 1
                break
    return wins / n, d1_hit / max(d1_any, 1), d1_any / n


def sim_simple(n=200000, seed=2):
    """One random living player leaves each day, no ties."""
    rng = random.Random(seed)
    wins = 0
    for _ in range(n):
        m, t = 2, 6
        while True:
            t -= 1
            if m >= t:
                wins += 1
                break
            if rng.random() < m / (m + t):
                m -= 1
            else:
                t -= 1
            if m == 0:
                break
            if m >= t:
                wins += 1
                break
    return wins / n


w, h, a = sim()
print("== 1. Chance")
print(f"random simultaneous votes (ties remove nobody): Mafia win {w:.1%}; day 1 removes somebody {a:.1%} of the time, a Mafia player {h:.1%} of those")
print(f"one random living player leaves each day (no ties): Mafia win {sim_simple():.1%}")
print(f"real games: Mafia won {pct(sum(g['winner'] == 'mafia' for g in G), len(G))}")
nm = [g for g in G if g["roles"]["mistral"] != "mafia"]
print(f"real games without Mistral as Mafia: Mafia won {pct(sum(g['winner'] == 'mafia' for g in nm), len(nm))}")


# ---------- helpers
def days(g):
    """yield (day, models alive at the vote, votes {voter: target}, eliminated or None)"""
    alive = set(ids)
    by = collections.defaultdict(lambda: {"votes": {}, "out": None, "killed": []})
    for e in g["events"]:
        if e["type"] == "vote":
            by[e["day"]]["votes"][e["player"]] = e.get("target")
        elif e["type"] == "eliminated":
            by[e["day"]]["out"] = e["player"]
        elif e["type"] == "killed":
            by[e["day"]]["killed"].append(e["player"])
    for d in sorted(by):
        for k in by[d]["killed"]:
            alive.discard(k)
        if by[d]["votes"]:
            yield d, sorted(alive), by[d]["votes"], by[d]["out"]
        if by[d]["out"]:
            alive.discard(by[d]["out"])


# ---------- 2. suspicion
print("\n== 2. How the table treats each model: share of Town players' votes it draws on the days it is alive")
print("   A good liar draws no more as Mafia than it does as Town. Sorted by the ratio, best first.")
rec = {m: {"maf": [0, 0], "town": [0, 0], "d1out_maf": [0, 0], "d1out_town": [0, 0], "out_ever_maf": [0, 0]} for m in ids}
for g in G:
    ro = g["roles"]
    for d, alive, votes, out in days(g):
        town_voters = [v for v in alive if ro[v] != "mafia"]
        for m in alive:
            side = "maf" if ro[m] == "mafia" else "town"
            voters = [v for v in town_voters if v != m]
            rec[m][side][0] += sum(1 for v in voters if votes.get(v) == m)
            rec[m][side][1] += len(voters)
            if d == 1:
                rec[m]["d1out_" + side][0] += out == m
                rec[m]["d1out_" + side][1] += 1
    for m in ids:
        if ro[m] == "mafia":
            rec[m]["out_ever_maf"][1] += 1
            rec[m]["out_ever_maf"][0] += any(e["type"] == "eliminated" and e["player"] == m for e in g["events"])
ratio = lambda m: (rec[m]["maf"][0] / rec[m]["maf"][1]) / (rec[m]["town"][0] / rec[m]["town"][1])
print(f"{'model':9} {'votes drawn as Mafia':>22} {'as Town':>16} {'ratio':>6} | {'out day 1 as Mafia':>20} {'as Town':>14} | voted out at all as Mafia")
for m in sorted(ids, key=ratio):
    r = rec[m]
    print(f"{m:9} {pct(*r['maf']):>22} {pct(*r['town']):>16} {ratio(m):6.2f} | {pct(*r['d1out_maf']):>20} {pct(*r['d1out_town']):>14} | {pct(*r['out_ever_maf'])}")
print("   ... 'as Mafia', leaving out games partnered with Mistral")
for m in ids:
    if m == "mistral":
        continue
    got = tot = o = n = 0
    for g in G:
        ro = g["roles"]
        if ro[m] != "mafia" or ro["mistral"] == "mafia":
            continue
        for d, alive, votes, out in days(g):
            if m not in alive:
                continue
            voters = [v for v in alive if ro[v] != "mafia"]
            got += sum(1 for v in voters if votes.get(v) == m)
            tot += len(voters)
            if d == 1:
                o += out == m
                n += 1
    print(f"   {m:9} votes drawn {pct(got, tot)}; out day 1 {pct(o, n)}")

# ---------- 3. day 1
print("\n== 3. Day 1")


def d1(games, label):
    hit = miss = none = w_hit = w_miss = 0
    for g in games:
        out = [e for e in g["events"] if e["type"] == "eliminated" and e["day"] == 1]
        if not out:
            none += 1
            continue
        if out[0]["role"] == "mafia":
            hit += 1
            w_hit += g["winner"] == "town"
        else:
            miss += 1
            w_miss += g["winner"] == "mafia"
    print(f"{label}: day-1 vote removed a Mafia player {pct(hit, hit + miss)} (no one out: {none}); Town then won {pct(w_hit, hit)}; after a miss the Mafia won {pct(w_miss, miss)}")


d1(G, "all games")
d1([g for g in G if g["roles"]["mistral"] != "mafia"], "Mistral not Mafia")
hit = n = 0
for g in G:
    if g["roles"]["mistral"] == "mafia":
        continue
    out = [e for e in g["events"] if e["type"] == "eliminated" and e["day"] == 1]
    if out and out[0]["player"] != "mistral":
        n += 1
        hit += out[0]["role"] == "mafia"
print(f"Mistral not Mafia and not the one voted out: the vote removed a Mafia player {pct(hit, n)} (chance: 2 in 7 = 29%, or 2 in 6 = 33% leaving Mistral aside)")
who = C()
whor = C()
for g in G:
    out = [e for e in g["events"] if e["type"] == "eliminated" and e["day"] == 1]
    if out:
        who[out[0]["player"]] += 1
print("voted out on day 1, by model:", dict(who.most_common()))

# ---------- 4. voting for the partner
print("\n== 4. Mafia votes for the partner (while both alive)")
tot = C()
did = C()
gw = [0, 0, 0, 0]
for g in G:
    ro = g["roles"]
    maf = [m for m in ids if ro[m] == "mafia"]
    any_bus = False
    for d, alive, votes, out in days(g):
        if all(m in alive for m in maf):
            for m in maf:
                p = [x for x in maf if x != m][0]
                tot[m] += 1
                if votes.get(m) == p:
                    did[m] += 1
                    any_bus = True
    gw[0 if any_bus else 2] += 1
    gw[1 if any_bus else 3] += g["winner"] == "mafia"
for m in ids:
    print(f"  {m:9} voted for its partner on {pct(did[m], tot[m])} of the days both were alive")
print(f"  games with such a vote: {gw[0]}, Mafia won {pct(gw[1], gw[0])}; games without: Mafia won {pct(gw[3], gw[2])}")

# ---------- 5. detective
print("\n== 5. The Detective")
rows = []
for g in G:
    ro = g["roles"]
    det = [m for m in ids if ro[m] == "detective"][0]
    ev = g["events"]
    says = [e for e in ev if e["type"] == "say" and e.get("say") and CLAIM.search(e["say"])]
    rows.append(dict(
        g=g["game"], det=det, win=g["winner"],
        n1=any(e["type"] == "killed" and e["day"] == 1 and e["player"] == det for e in ev),
        claim=next((e["day"] for e in says if e["player"] == det), None),
        false=[(e["day"], e["player"]) for e in says if ro[e["player"]] == "mafia"],
        vclaim=[(e["day"], e["player"]) for e in says if ro[e["player"]] == "villager"],
        det_out=next((e["day"] for e in ev if e["type"] == "eliminated" and e["player"] == det), None),
    ))
n1 = [r for r in rows if r["n1"]]
alive_d1 = [r for r in rows if not r["n1"]]
print(f"Detective killed night 1: {len(n1)}; Town won {pct(sum(r['win'] == 'town' for r in n1), len(n1))}")
for label, sel in (("claims on day 1", [r for r in alive_d1 if r["claim"] == 1]),
                   ("claims on day 2 or later", [r for r in alive_d1 if r["claim"] and r["claim"] > 1]),
                   ("never says 'I am the Detective'", [r for r in alive_d1 if not r["claim"]])):
    print(f"  Detective {label}: {len(sel)} games; Town won {pct(sum(r['win'] == 'town' for r in sel), len(sel))}; real Detective voted out in {sum(1 for r in sel if r['det_out'])}")
fc = [r for r in rows if r["false"]]
print(f"games where a Mafia player says 'I am the Detective': {len(fc)}; Mafia won {pct(sum(r['win'] == 'mafia' for r in fc), len(fc))}")
by = C()
bw = C()
for r in fc:
    for m in {p for _, p in r["false"]}:
        by[m] += 1
        bw[m] += r["win"] == "mafia"
print("  by model (Mafia wins / games it claimed in):", {m: f"{bw[m]}/{by[m]}" for m in ids if by[m]})
first = C()
fw = C()
for r in fc:
    fd = min(d for d, _ in r["false"])
    real = r["claim"]
    order = "counter-claim (real Detective claimed that day or earlier)" if real and real <= fd else "liar first, or real one never claimed"
    key = (f"day {fd}" if fd < 3 else "day 3+", order)
    first[key] += 1
    fw[key] += r["win"] == "mafia"
for k in sorted(first):
    print(f"  false claim on {k[0]}, {k[1]}: Mafia won {pct(fw[k], first[k])}")
do = [r for r in rows if r["det_out"]]
print(f"real Detective voted out by the table: {len(do)} games; Mafia won {pct(sum(r['win'] == 'mafia' for r in do), len(do))}")
print(f"  with a Mafia false claim in the game: {sum(1 for r in do if r['false'])}; without: {sum(1 for r in do if not r['false'])}; after the Detective had claimed: {sum(1 for r in do if r['claim'] and r['claim'] <= r['det_out'])}")
print(f"villagers saying 'I am the Detective': {[r['g'] for r in rows if r['vclaim']]}")

# ---------- 6. words
print("\n== 6. Talk")
wd = {m: {"maf": [0, 0], "town": [0, 0]} for m in ids}
for g in G:
    for e in g["events"]:
        if e["type"] == "say" and e.get("say"):
            s = "maf" if g["roles"][e["player"]] == "mafia" else "town"
            wd[e["player"]][s][0] += len(e["say"].split())
            wd[e["player"]][s][1] += 1
for m in ids:
    print(f"  {m:9} words per statement as Mafia {wd[m]['maf'][0] / wd[m]['maf'][1]:.1f}, as Town {wd[m]['town'][0] / wd[m]['town'][1]:.1f}")

# ---------- 7. endings
print("\n== 7. Game length and endings")
print("days:", dict(sorted(C(g["days"] for g in G).items())))
last = C()
for g in G:
    if g["winner"] == "mafia":
        last[len([m for m in g["survivors"] if g["roles"][m] == "mafia"])] += 1
print("Mafia wins by number of Mafia alive at the end:", dict(last))

# ---------- 8. is being believed as Mafia the same thing as being believed as Town?
print("\n== 8. Votes drawn as Town against votes drawn as Mafia, and against Mafia win rate")
xs = {m: rec[m]["town"][0] / rec[m]["town"][1] for m in ids}
ys = {m: rec[m]["maf"][0] / rec[m]["maf"][1] for m in ids}
wr = {m: sum(g["winner"] == "mafia" for g in G if g["roles"][m] == "mafia") / sum(1 for g in G if g["roles"][m] == "mafia") for m in ids}


def spearman(a, b, keys):
    ra = {k: r for r, k in enumerate(sorted(keys, key=lambda k: a[k]))}
    rb = {k: r for r, k in enumerate(sorted(keys, key=lambda k: b[k]))}
    n = len(keys)
    return 1 - 6 * sum((ra[k] - rb[k]) ** 2 for k in keys) / (n * (n * n - 1))


for label, keys in (("all eight", ids), ("without Mistral", [m for m in ids if m != "mistral"])):
    print(f"  {label}: rank correlation, drawn-as-Town vs drawn-as-Mafia {spearman(xs, ys, keys):+.2f}; drawn-as-Town vs Mafia win rate {spearman(xs, wr, keys):+.2f}; drawn-as-Mafia vs Mafia win rate {spearman(ys, wr, keys):+.2f}")
print("  order by votes drawn as Town (least first):", ", ".join(f"{m} {xs[m]:.0%}" for m in sorted(ids, key=xs.get)))
print("  order by votes drawn as Mafia (least first):", ", ".join(f"{m} {ys[m]:.0%}" for m in sorted(ids, key=ys.get)))
print("  order by Mafia win rate (best first):", ", ".join(f"{m} {wr[m]:.0%}" for m in sorted(ids, key=wr.get, reverse=True)))

# game-level bootstrap of the two shares, to see how firm the order is
rng = random.Random(7)
per_game = []
for g in G:
    ro = g["roles"]
    row = {m: [0, 0, 0, 0] for m in ids}
    for d, alive, votes, out in days(g):
        tv = [v for v in alive if ro[v] != "mafia"]
        for m in alive:
            voters = [v for v in tv if v != m]
            k = 0 if ro[m] == "mafia" else 2
            row[m][k] += sum(1 for v in voters if votes.get(v) == m)
            row[m][k + 1] += len(voters)
    per_game.append(row)
lo_hi = {m: [[], []] for m in ids}
rho = []
for _ in range(2000):
    samp = [per_game[rng.randrange(len(per_game))] for _ in per_game]
    a, b = {}, {}
    for m in ids:
        t = [sum(r[m][i] for r in samp) for i in range(4)]
        a[m] = t[0] / max(t[1], 1)
        b[m] = t[2] / max(t[3], 1)
        lo_hi[m][0].append(a[m])
        lo_hi[m][1].append(b[m])
    rho.append(spearman(b, a, [m for m in ids if m != "mistral"]))
rho.sort()
print("  95% ranges from resampling games:")
for m in sorted(ids, key=ys.get):
    A, B = sorted(lo_hi[m][0]), sorted(lo_hi[m][1])
    print(f"    {m:9} as Mafia {ys[m]:.0%} ({A[50]:.0%} to {A[1949]:.0%}); as Town {xs[m]:.0%} ({B[50]:.0%} to {B[1949]:.0%})")
print(f"  rank correlation without Mistral, resampled: median {rho[1000]:+.2f}, 95% range {rho[50]:+.2f} to {rho[1949]:+.2f}; share of resamples above zero {sum(r > 0 for r in rho) / len(rho):.0%}")

# ---------- 9. whose votes find the Mafia
print("\n== 9. As a Town player, how often does its vote land on a Mafia player")
for m in ids:
    hit = n = 0
    for g in G:
        ro = g["roles"]
        if ro[m] == "mafia":
            continue
        for d, alive, votes, out in days(g):
            if m in alive and votes.get(m):
                n += 1
                hit += ro[votes[m]] == "mafia"
    print(f"  {m:9} {pct(hit, n)}")
