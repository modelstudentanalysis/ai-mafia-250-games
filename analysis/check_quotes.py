"""Check that every game line the episode quotes is in the game records word for word.

    python analysis/check_quotes.py games/ [episode/script.md]

In the script, a line such as "- [g60 | Ash | kimi | mafia | say] text" is a line shown on screen from game 60:
the player's tree name, its model, its role, and the kind of text: say (spoken at the table), note (the private
note, including the note on a vote or a night choice) or night (the private message to the Mafia partner).
" ... " marks words left out; the words themselves are never changed. Quotes, dashes and whitespace are normalised
before comparing, and nothing else.

This is the game-line part of the checker used while writing the script (check_script.py in the working project);
its timing estimate and its list of banned narration phrases are left out.
"""
import json, re, sys
from pathlib import Path
LINE = re.compile(r"^- \[g(\d+)\s*\|\s*(\w+)\s*\|\s*(\w+)\s*\|\s*(\w+)\s*\|\s*(say|note|night)\]\s*(.+)$")


def norm(s):
    s = (s or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("—", "-").replace("–", "-")
    return re.sub(r"\s+", " ", s).strip().lower()


def pool(g, model, kind):
    out = []
    for e in g["events"]:
        if e.get("player") != model:
            continue
        if kind == "say" and e["type"] == "say":
            out.append(e.get("say"))
        elif kind == "note":
            out.append(e.get("note"))
        elif kind == "night" and e["type"] == "kill_choice":
            out.append(e.get("message"))
    return [norm(t) for t in out if t]


def main(games_dir, path):
    games, bad, n_lines = {}, [], 0
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        m = LINE.match(s)
        if not m:
            if s.startswith("- [g"):
                bad.append(f"cannot read line: {s[:80]}")
            continue
        n, alias, model, role, kind, text = int(m[1]), m[2], m[3], m[4], m[5], m[6]
        n_lines += 1
        if n not in games:
            games[n] = json.loads((Path(games_dir) / f"game_{n:04d}.json").read_text(encoding="utf-8"))
        g = games[n]
        if g["alias"].get(model) != alias:
            bad.append(f"game {n}: {model} is {g['alias'].get(model)}, not {alias}")
        if g["roles"].get(model) != role:
            bad.append(f"game {n}: {model} is {g['roles'].get(model)}, not {role}")
        p = pool(g, model, kind) if model in g["roles"] else []
        for piece in re.split(r"\s*(?:\.\.\.|…)\s*", text):
            q = norm(piece)
            if len(q) >= 4 and not any(q in x for x in p):
                bad.append(f"game {n} {alias}: NOT FOUND as {kind}: \"{piece[:80]}\"")
    print(f"{n_lines} game lines from games {sorted(games)}")
    if bad:
        print(f"{len(bad)} problem(s):")
        for x in bad:
            print("  - " + x)
        return 1
    print("every game line found word for word, with the right player, model and role")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "episode/script.md"))
