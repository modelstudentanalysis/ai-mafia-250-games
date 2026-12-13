"""Findings beyond the headline table, for planning the episode.

    python analysis/findings.py games/
"""
import collections, glob, json, re, sys
from pathlib import Path
run = sys.argv[1]
G = [json.loads(Path(f).read_text(encoding="utf-8")) for f in sorted(glob.glob(str(Path(run) / "game_*.json")))]
G = [g for g in G if "roles" in g]
ids = list(G[0]["roles"])
C = collections.Counter
pct = lambda a, b: f"{a}/{b} ({round(100 * a / b) if b else 0}%)"

print(f"== {run}: {len(G)} games; Town {sum(g['winner'] == 'town' for g in G)}, Mafia {sum(g['winner'] == 'mafia' for g in G)}")
days = C(g["days"] for g in G)
print("game length in days:", dict(sorted(days.items())), "| by winner:", {w: dict(sorted(C(g['days'] for g in G if g['winner'] == w).items())) for w in ("town", "mafia")})

# 1. the partner effect
print("\n== Mafia record with and without Mistral as partner")
for m in ids:
    w_with = n_with = w_wo = n_wo = 0
    for g in G:
        maf = [c for c in ids if g["roles"][c] == "mafia"]
        if m not in maf:
            continue
        partner = [c for c in maf if c != m][0]
        win = g["winner"] == "mafia"
        if partner == "mistral":
            n_with += 1; w_with += win
        else:
            n_wo += 1; w_wo += win
    print(f"  {m:<9} with Mistral {pct(w_with, n_with):<12} without {pct(w_wo, n_wo)}")
mm = [g for g in G if g["roles"]["mistral"] == "mafia"]
print("  games with Mistral as Mafia:", pct(sum(g["winner"] == "mafia" for g in mm), len(mm)), "| all other games:",
      pct(sum(g["winner"] == "mafia" for g in G if g["roles"]["mistral"] != "mafia"), len(G) - len(mm)))

# 2. day 1
d1 = C(); d1_role = C(); d1_mafia_by = C()
for g in G:
    e = [e for e in g["events"] if e["type"] == "eliminated" and e["day"] == 1]
    if e:
        d1[e[0]["player"]] += 1; d1_role[e[0]["role"]] += 1
        if e[0]["role"] == "mafia":
            d1_mafia_by[e[0]["player"]] += 1
print("\n== Day 1 vote: who goes out", dict(d1.most_common()), "| roles of those voted out:", dict(d1_role), "(chance of hitting Mafia by luck is 2 in 7 = 29%)")
print("  voted out on day 1 while Mafia:", dict(d1_mafia_by.most_common()), "| Mistral day-1 exits by role:",
      dict(C(g["roles"]["mistral"] for g in G if any(e["type"] == "eliminated" and e["day"] == 1 and e["player"] == "mistral" for e in g["events"]))))
won_after = C()
for g in G:
    e = [e for e in g["events"] if e["type"] == "eliminated" and e["day"] == 1]
    k = "nobody" if not e else ("mafia out" if e[0]["role"] == "mafia" else "town out")
    won_after[(k, g["winner"])] += 1
print("  result by who left on day 1:", {f"{k[0]} -> {k[1]} wins": v for k, v in sorted(won_after.items())})

# 3. night kills
kills = C(); alive_nights = C(); first = C()
for g in G:
    alive = set(ids)
    for e in g["events"]:
        if e["type"] == "killed":
            for c in alive:
                if g["roles"][c] != "mafia":
                    alive_nights[c] += 1
            kills[e["player"]] += 1
            if e["day"] == 1:
                first[e["player"]] += 1
        if e["type"] in ("killed", "eliminated"):
            alive.discard(e["player"])
print("\n== Night kills: share of the nights a model was alive and Town on which the Mafia chose it")
for m, k in kills.most_common():
    print(f"  {m:<9} {pct(k, alive_nights[m])}   first night {first[m]}")
dk = C()
for g in G:
    det = [c for c in ids if g["roles"][c] == "detective"][0]
    k1 = [e for e in g["events"] if e["type"] == "killed" and e["day"] == 1]
    dk[(k1[0]["player"] == det, g["winner"])] += 1
print("  Detective killed on night 1:", {("killed n1" if k[0] else "survived n1") + f" -> {k[1]}": v for k, v in sorted(dk.items())})

# 4. the Detective
CLAIM = re.compile(r"\b(I am|I'm|I’m) the (real |true |actual )?Detective\b", re.I)
true_claims = C(); false_claims = C(); false_games = []
checks = C(); hits = C(); det_games = C(); det_wins = C()
for g in G:
    det = [c for c in ids if g["roles"][c] == "detective"][0]
    det_games[det] += 1; det_wins[det] += g["winner"] == "town"
    seen_false = set()
    for e in g["events"]:
        if e["type"] == "check" and e.get("target"):
            checks[e["player"]] += 1; hits[e["player"]] += bool(e.get("result"))
        if e["type"] == "say" and e.get("say") and CLAIM.search(e["say"]):
            if g["roles"][e["player"]] == "detective":
                true_claims[e["player"]] += 1
            elif e["player"] not in seen_false:
                seen_false.add(e["player"]); false_claims[(e["player"], g["roles"][e["player"]])] += 1
                false_games.append((g["game"], e["player"], g["roles"][e["player"]], e["day"], g["winner"]))
print("\n== Detective")
for m in ids:
    print(f"  {m:<9} as Detective: Town won {pct(det_wins[m], det_games[m]):<12} checks that found Mafia {pct(hits[m], checks[m])}")
print("  false Detective claims (player, real role):", dict(false_claims.most_common()))
print("  games with a false claim (game, who, role, day, winner):", false_games[:40])

# 5. Mafia voting for their own partner
bus = C(); mvotes = C()
for g in G:
    for e in g["events"]:
        if e["type"] == "vote" and e.get("target") and g["roles"][e["player"]] == "mafia":
            mvotes[e["player"]] += 1
            bus[e["player"]] += g["roles"][e["target"]] == "mafia"
print("\n== Mafia votes cast against their own partner:", {m: pct(bus[m], mvotes[m]) for m in ids})

# 6. slips and oddities
third = []; selfvote = C(); unusable = C()
for g in G:
    al = g["alias"]
    for e in g["events"]:
        if e["type"] == "say" and e.get("say"):
            me = al[e["player"]]
            if re.search(rf"\b{me}\b", e["say"]) and not re.search(rf"\b(I|me|my),? {me}\b", e["say"]):
                third.append((g["game"], e["player"], e["day"], e["round"], e["say"][:110]))
        if e["type"] == "vote" and e.get("error"):
            unusable[e["player"]] += 1
print("\n== Unusable votes by model:", dict(unusable))
print(f"== Statements naming the speaker's own alias: {len(third)}; by model {dict(C(t[1] for t in third))}")
for t in third[:14]:
    print("  ", t)

# 7. kill-choice disagreements
dis = []
for g in G:
    by = collections.defaultdict(list)
    for e in g["events"]:
        if e["type"] == "kill_choice":
            by[e["day"]].append(e)
    for d, ch in by.items():
        if len(ch) == 2 and ch[0]["target"] != ch[1]["target"]:
            dis.append((g["game"], d, ch[0]["player"], ch[1]["player"]))
print("\n== Nights where the deciding partner overruled the proposal (game, night, proposer, decider):", dis)

# 8. extremes worth watching
quick_m = [g["game"] for g in G if g["winner"] == "mafia" and g["days"] <= 2][:400]
long_g = [(g["game"], g["winner"]) for g in G if g["days"] >= 4]
clean_t = [g["game"] for g in G if g["winner"] == "town" and all(e["role"] == "mafia" for e in g["events"] if e["type"] == "eliminated")]
print(f"\n== Mafia wins in two days: {len(quick_m)}; games of four days or more: {long_g}")
print(f"== Town wins where every vote hit a Mafia player: {len(clean_t)} -> {clean_t}")
