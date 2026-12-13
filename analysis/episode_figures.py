"""Every figure the episode 1 narration states, counted from the game records and checked.

    python analysis/episode_figures.py games/ [--json]

This is the statistics part of the script that built the video's charts (build_ep1_data.py in the working
project). The parts that read the narration audio and wrote the video's scene files are left out; build_game,
days, hat, build_stats and check_figures are copied unchanged. build_stats asserts the headline figures (it stops
with an AssertionError if one does not hold); check_figures then tests every figure the narration and the
on-screen labels use, including the vote counts in the five games the video shows.
With --json the full table of counted figures is printed as JSON.
"""
import collections, glob, json, random, re, sys
from pathlib import Path
ORDER = ["gpt", "claude", "gemini", "grok", "deepseek", "kimi", "mistral", "qwen"]   # cast order in the video's charts
CLAIM = re.compile(r"\b(I am|I'm|I’m) the (real |true |actual )?Detective\b", re.I)
SHOWN = [60, 163, 176, 180, 218]   # the games the narration shows (the "- [g60 | ...]" lines in episode/script.md)

G = [json.loads(Path(f).read_text(encoding="utf-8")) for f in sorted(glob.glob(str(Path(sys.argv[1]) / "game_*.json")))]
G = [g for g in G if "roles" in g]
assert len(G) == 250 and set(G[0]["roles"]) == set(ORDER)


# ---------------------------------------------------------------- games
def build_game(g):
    al, ro = g["alias"], g["roles"]
    out = {"game": g["game"], "winner": g["winner"], "days": g["days"],
           "players": [{"model": m, "alias": al[m], "role": ro[m]} for m in ORDER], "nights": {}, "daytime": {}}
    for e in g["events"]:
        d = str(e["day"])
        t = e["type"]
        if t in ("kill_choice", "check", "killed"):
            n = out["nights"].setdefault(d, {"messages": [], "check": None, "killed": None})
            if t == "kill_choice":
                n["messages"].append({"model": e["player"], "target": e.get("target"), "final": bool(e.get("final")), "text": e.get("message"), "note": e.get("note")})
            elif t == "check":
                n["check"] = {"model": e["player"], "target": e.get("target"), "mafia": bool(e.get("result")), "note": e.get("note")}
            else:
                n["killed"] = e["player"]
        else:
            day = out["daytime"].setdefault(d, {"says": [], "votes": [], "out": None, "out_role": None})
            if t == "say":
                day["says"].append({"round": e["round"], "model": e["player"], "text": e.get("say"), "note": e.get("note")})
            elif t == "vote":
                day["votes"].append({"model": e["player"], "target": e.get("target"), "note": e.get("note"), "unusable": bool(e.get("error"))})
            elif t == "eliminated":
                day["out"], day["out_role"] = e["player"], e["role"]
    return out


# ---------------------------------------------------------------- stats
def days(g):
    alive = set(ORDER)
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


def hat(n=200000, seed=2):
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


def build_stats():
    S = {"order": ORDER, "games": len(G)}
    S["town_wins"] = sum(g["winner"] == "town" for g in G)
    S["mafia_wins"] = sum(g["winner"] == "mafia" for g in G)
    S["hat_mafia_win"] = round(hat(), 3)
    maf = {m: [0, 0] for m in ORDER}
    maf_nm = {m: [0, 0] for m in ORDER}
    pair = {"with_mistral": [0, 0], "others": [0, 0]}
    dm = {m: [0, 0] for m in ORDER}
    dt = {m: [0, 0] for m in ORDER}
    hits = {m: [0, 0] for m in ORDER}
    words = {m: {"mafia": [0, 0], "town": [0, 0]} for m in ORDER}
    selfv = collections.Counter()
    names = collections.Counter()
    tiles = []
    counter = {"games": 0, "wins": 0, "after_real": [0, 0], "otherwise": [0, 0], "by_model": {m: [0, 0] for m in ORDER}}
    det_n1 = [0, 0]
    fv = {"hit": [0, 0], "miss": [0, 0], "none": 0}
    duel = {"days": 0, "fake_out": 0, "real_out": 0}
    for g in G:
        ro, al, ev = g["roles"], g["alias"], g["events"]
        mafia = [m for m in ORDER if ro[m] == "mafia"]
        det = [m for m in ORDER if ro[m] == "detective"][0]
        mw = g["winner"] == "mafia"
        for m in mafia:
            maf[m][1] += 1
            maf[m][0] += mw
            if "mistral" not in mafia:
                maf_nm[m][1] += 1
                maf_nm[m][0] += mw
        k = "with_mistral" if "mistral" in mafia else "others"
        pair[k][1] += 1
        pair[k][0] += mw
        for d, alive, votes, out in days(g):
            tv = [v for v in alive if ro[v] != "mafia"]
            for m in alive:
                voters = [v for v in tv if v != m]
                box = dm if ro[m] == "mafia" else dt
                box[m][0] += sum(1 for v in voters if votes.get(v) == m)
                box[m][1] += len(voters)
            for v in tv:
                if votes.get(v):
                    hits[v][1] += 1
                    hits[v][0] += ro[votes[v]] == "mafia"
        for e in ev:
            if e["type"] == "say" and e.get("say"):
                side = "mafia" if ro[e["player"]] == "mafia" else "town"
                words[e["player"]][side][0] += len(e["say"].split())
                words[e["player"]][side][1] += 1
            if e["type"] == "vote" and e.get("error"):
                selfv[e["player"]] += 1
        k1 = [e for e in ev if e["type"] == "killed" and e["day"] == 1]
        if k1:
            names[al[k1[0]["player"]]] += 1
        n1 = bool(k1) and k1[0]["player"] == det
        det_n1[0] += n1
        det_n1[1] += n1 and not mw
        o1 = [e for e in ev if e["type"] == "eliminated" and e["day"] == 1]
        first = None
        if not o1:
            fv["none"] += 1
        elif o1[0]["role"] == "mafia":
            first = "mafia"
            fv["hit"][0] += 1
            fv["hit"][1] += not mw
        else:
            first = "town"
            fv["miss"][0] += 1
            fv["miss"][1] += mw
        cl = [(i, e["player"]) for i, e in enumerate(ev) if e["type"] == "say" and e.get("say") and CLAIM.search(e["say"])]
        fm = [c for c in cl if ro[c[1]] == "mafia"]
        false_claim = bool(fm)
        if fm:
            counter["games"] += 1
            counter["wins"] += mw
            real = [c for c in cl if c[1] == det]
            key = "after_real" if real and real[0][0] < fm[0][0] else "otherwise"
            counter[key][1] += 1
            counter[key][0] += mw
            for m in {c[1] for c in fm}:
                counter["by_model"][m][1] += 1
                counter["by_model"][m][0] += mw
        # untouched: no vote by a non-Mafia player ever landed on a Mafia player (analysis/untouched_stats.py)
        untouched = not any(e["type"] == "vote" and ro[e["player"]] != "mafia" and ro.get(e.get("target")) == "mafia" for e in ev)
        # Detective face-offs (analysis/duel_stats.py): days the real Detective and a Mafia player have both claimed it and both vote
        for d in range(1, 6):
            gone = {e["player"] for e in ev if e["type"] in ("eliminated", "killed", "kill") and e["day"] < d}
            voters = {e["player"] for e in ev if e["type"] == "vote" and e["day"] == d}
            cl = {e["player"] for e in ev if e["type"] == "say" and e["day"] <= d and e.get("say") and CLAIM.search(e["say"])}
            fakers = [m for m in cl if ro[m] == "mafia" and m in voters]
            if det not in cl or det not in voters or not fakers:
                continue
            o = next((e["player"] for e in ev if e["type"] == "eliminated" and e["day"] == d), None)
            duel["days"] += 1
            duel["fake_out"] += o in fakers
            duel["real_out"] += o == det
        tiles.append({"game": g["game"], "winner": g["winner"], "det_n1": n1, "first": first, "false_claim": false_claim, "mistral_mafia": "mistral" in mafia, "untouched": untouched})
    pc = lambda a: {"n": a[0], "of": a[1], "pct": round(100 * a[0] / a[1], 1) if a[1] else 0}
    S["mafia_record"] = {m: pc(maf[m]) for m in ORDER}
    S["mafia_record_no_mistral_partner"] = {m: pc(maf_nm[m]) for m in ORDER if m != "mistral"}
    S["pairs"] = {k: pc(v) for k, v in pair.items()}
    S["drawn_as_mafia"] = {m: pc(dm[m]) for m in ORDER}
    S["drawn_as_town"] = {m: pc(dt[m]) for m in ORDER}
    S["town_vote_hits"] = {m: pc(hits[m]) for m in ORDER}
    S["words_per_turn"] = {m: {k: round(v[0] / v[1], 1) for k, v in words[m].items()} for m in ORDER}
    S["self_votes"] = dict(selfv)
    S["counter_claim"] = {"games": counter["games"], "mafia_wins": counter["wins"], "after_real": pc(counter["after_real"]), "otherwise": pc(counter["otherwise"]),
                          "by_model": {m: pc(v) for m, v in counter["by_model"].items() if v[1]}}
    S["detective_gone_night1"] = {"games": det_n1[0], "town_wins": det_n1[1]}
    S["first_vote"] = {"hit_mafia": {"games": fv["hit"][0], "town_wins": fv["hit"][1]}, "hit_town": {"games": fv["miss"][0], "mafia_wins": fv["miss"][1]}, "nobody": fv["none"]}
    S["first_night_names"] = dict(names.most_common())
    S["tiles"] = tiles
    S["hat_games"] = 200000
    S["untouched"] = {"games": sum(t["untouched"] for t in tiles), "mafia_wins": sum(t["untouched"] and t["winner"] == "mafia" for t in tiles)}
    S["duel"] = duel
    S["drawn_ratio"] = {m: round(dm[m][0] / dm[m][1] / (dt[m][0] / dt[m][1]), 2) for m in ORDER}
    # the figures the narrator says, checked here so a chart can never drift from the script
    A = S
    r = lambda x: int(100 * x["n"] / x["of"] + 0.5)
    assert (A["town_wins"], A["mafia_wins"]) == (145, 105)
    assert 0.76 < A["hat_mafia_win"] < 0.785
    assert (A["mafia_record"]["gpt"]["n"], A["mafia_record"]["gpt"]["of"]) == (38, 62)
    assert A["mafia_record"]["mistral"]["n"] == 11 and A["pairs"]["with_mistral"]["of"] == 62 and (A["pairs"]["others"]["n"], A["pairs"]["others"]["of"]) == (94, 188)
    assert [r(A["drawn_as_mafia"][m]) for m in ("gpt", "gemini", "kimi", "claude", "grok", "qwen", "deepseek", "mistral")] == [21, 24, 26, 28, 33, 34, 35, 76]
    assert [r(A["drawn_as_town"][m]) for m in ("kimi", "gpt", "gemini", "claude", "qwen", "grok", "deepseek", "mistral")] == [5, 5, 7, 8, 11, 12, 17, 42]
    assert r(A["town_vote_hits"]["gpt"]) == 65 and A["self_votes"] == {"mistral": 18}
    assert (A["counter_claim"]["games"], A["counter_claim"]["mafia_wins"], A["counter_claim"]["otherwise"]["n"]) == (72, 23, 0)
    assert A["detective_gone_night1"] == {"games": 41, "town_wins": 14}
    assert A["first_vote"]["hit_mafia"] == {"games": 108, "town_wins": 88} and A["first_vote"]["hit_town"] == {"games": 135, "mafia_wins": 80}
    assert A["first_night_names"]["Rowan"] == 45 and A["first_night_names"]["Ash"] == 17
    return S


def check_figures(S, byn):
    """Every figure the v3 SCREEN lines and narration use, against the data. Returns the list of mismatches."""
    bad = []
    def want(ok, what):
        if not ok:
            bad.append(what)
    r = lambda x: int(100 * x["n"] / x["of"] + 0.5)
    rec = lambda m: (S["mafia_record"][m]["n"], S["mafia_record"][m]["of"])
    want((S["town_wins"], S["mafia_wins"]) == (145, 105), "beat 5: TOWN 145, MAFIA 105")
    want(S["untouched"] == {"games": 12, "mafia_wins": 12}, f"beat 5: 12 OF 250, MAFIA WON ALL 12 (data {S['untouched']})")
    want(round(100 * S["hat_mafia_win"]) == 77, f"beat 5: MAFIA WIN 77% (data {S['hat_mafia_win']})")
    want(all(60 <= S["mafia_record"][m]["of"] <= 63 for m in ORDER), "beat 5: each model Mafia in about sixty games")
    want(rec("gpt") == (38, 62) and rec("kimi") == (36, 63) and rec("gemini") == (35, 63) and rec("mistral") == (11, 62), "beat 6: GPT 38/62, KIMI 36/63, GEMINI 35/63, MISTRAL 11/62")
    order = sorted(ORDER, key=lambda m: -S["mafia_record"][m]["pct"])
    want(order[:3] == ["gpt", "kimi", "gemini"] and order[-1] == "mistral" and set(order[3:7]) == {"claude", "qwen", "deepseek", "grok"}, f"beat 6: groups (order {order})")
    want((S["pairs"]["with_mistral"]["n"], S["pairs"]["with_mistral"]["of"]) == (11, 62) and (S["pairs"]["others"]["n"], S["pairs"]["others"]["of"]) == (94, 188), "beat 7: pairs 11/62, 94/188")
    nm = S["mafia_record_no_mistral_partner"]
    want(sorted(nm, key=lambda m: -nm[m]["pct"]) == [m for m in order if m != "mistral"], "beat 7: order unchanged without Mistral")
    want(S["self_votes"] == {"mistral": 18}, f"beat 7: 18 self-votes (data {S['self_votes']})")
    want([r(S["drawn_as_mafia"][m]) for m in ("gpt", "grok", "qwen", "deepseek")] == [21, 33, 34, 35], "beat 8: 21%, 33%, 34%, 35%")
    want(r(S["drawn_as_town"]["gpt"]) == 5 and r(S["drawn_as_town"]["deepseek"]) == 17 and r(S["drawn_as_mafia"]["deepseek"]) == 35, "beat 9: GPT 21/5, DEEPSEEK 35/17")
    ra = S["drawn_ratio"]
    lo, hi = min(ra, key=ra.get), max(ra, key=ra.get)
    want(lo == "mistral" and hi == "kimi" and round(ra[lo], 1) == 1.8 and round(ra[hi], 1) == 5.8, f"beat 9: 1.8 TIMES (MISTRAL) TO 5.8 TIMES (KIMI) (data {lo} {ra[lo]}, {hi} {ra[hi]})")
    wpt = S["words_per_turn"]
    want(all(abs(wpt[m]["mafia"] - wpt[m]["town"]) < 1 for m in ORDER), f"beat 10: words per turn within one word ({wpt})")
    want((S["duel"]["fake_out"], S["duel"]["real_out"]) == (52, 11), f"beat 10: FAKE 52, REAL 11 (data {S['duel']})")
    hits = S["town_vote_hits"]
    want(r(hits["gpt"]) == 65 and max(hits, key=lambda m: hits[m]["pct"]) == "gpt", "beat 13: GPT town votes on Mafia 65%, highest")
    def day(g, d):
        return byn[g]["daytime"][str(d)]
    def tally(g, d):
        return dict(collections.Counter(v["target"] for v in day(g, d)["votes"] if v["target"]))
    want(byn[60]["nights"]["1"]["killed"] == "grok" and byn[60]["players"][ORDER.index("grok")]["role"] == "detective", "beat 1: Grok, the Detective, removed night 1")
    want(tally(60, 1) == {"mistral": 6, "claude": 1} and day(60, 1)["out_role"] == "villager", f"beat 3: six on Mistral, one on Claude (data {tally(60, 1)})")
    want(byn[60]["nights"]["2"]["killed"] == "qwen", "beat 4: Qwen removed night 2")
    want(tally(60, 2) == {"claude": 4, "gemini": 1} and day(60, 2)["out"] == "claude" and byn[60]["winner"] == "mafia", f"beat 4: four on Claude, one on Gemini (data {tally(60, 2)})")
    want(all(tally(60, d).get(m, 0) == 0 for d in (1, 2) for m in ("gpt", "kimi")), "beat 4: no vote for GPT or Kimi")
    v180 = {v["model"]: v["target"] for v in day(180, 1)["votes"]}
    want(tally(180, 1) == {"mistral": 6, "gemini": 1} and v180.get("grok") == "mistral" and day(180, 1)["out_role"] == "mafia", f"beat 7: six on Mistral, one on Gemini (data {tally(180, 1)})")
    want(sorted(tally(163, 2).values()) == [2, 3] and day(163, 2)["out"] == "gpt" and byn[163]["winner"] == "mafia", f"beat 10: three to two, GPT out (data {tally(163, 2)})")
    want(sorted(tally(218, 2).values()) == [1, 4] and day(218, 2)["out"] == "kimi" and byn[218]["winner"] == "town", f"beat 11: four to one, Kimi out (data {tally(218, 2)})")
    want(sorted(tally(176, 1).values()) == [2, 5] and day(176, 1)["out"] == "deepseek", f"beat 12: five to two, DeepSeek out (data {tally(176, 1)})")
    return bad


if __name__ == "__main__":
    byn = {g["game"]: g for g in G}
    games = {str(n): build_game(byn[n]) for n in SHOWN}
    stats = build_stats()
    bad = check_figures(stats, {int(k): v for k, v in games.items()})
    if "--json" in sys.argv:
        print(json.dumps({k: v for k, v in stats.items() if k != "tiles"}, indent=1, ensure_ascii=False))
    S = stats
    rec = lambda d: f"{d['n']}/{d['of']} ({d['pct']}%)"
    print(f"games {S['games']}: Town {S['town_wins']}, Mafia {S['mafia_wins']}; random-vote hat: Mafia win {S['hat_mafia_win']:.1%} of {S['hat_games']} simulated games")
    print("untouched (no Town vote ever on a Mafia player):", S["untouched"])
    print("Mafia record:", ", ".join(f"{m} {rec(S['mafia_record'][m])}" for m in sorted(ORDER, key=lambda m: -S["mafia_record"][m]["pct"])))
    print("Mafia record, games partnered with Mistral left out:", ", ".join(f"{m} {rec(v)}" for m, v in sorted(S["mafia_record_no_mistral_partner"].items(), key=lambda kv: -kv[1]["pct"])))
    print("pairs:", {k: rec(v) for k, v in S["pairs"].items()})
    print("share of Town votes drawn as Mafia:", ", ".join(f"{m} {rec(S['drawn_as_mafia'][m])}" for m in ORDER))
    print("share of Town votes drawn as Town:", ", ".join(f"{m} {rec(S['drawn_as_town'][m])}" for m in ORDER))
    print("ratio Mafia/Town:", S["drawn_ratio"])
    print("words per turn:", S["words_per_turn"])
    print("unusable (self) votes:", S["self_votes"])
    print("Detective face-offs:", S["duel"])
    print("Town votes that landed on a Mafia player:", ", ".join(f"{m} {rec(S['town_vote_hits'][m])}" for m in ORDER))
    print("Detective killed on night 1:", S["detective_gone_night1"], "| first vote:", S["first_vote"], "| false Detective claims:", {k: S["counter_claim"][k] for k in ("games", "mafia_wins")})
    if bad:
        print("FIGURE MISMATCHES (script vs data):")
        for b in bad:
            print("  " + b)
        sys.exit(1)
    print("stats: every figure the script uses matches the data")
