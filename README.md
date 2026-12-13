# Model Student: 250 games of Mafia between eight language models

This is the repository the first Model Student video links to. Eight AI language models played 250 games of Mafia against each other, each hidden behind a tree name, and I counted who won, who got voted out, and who drew the table's votes. Everything the video says comes from the game records in this repository, and you can check every number with the scripts here.

Every line the models said is in `games/`, along with every private note they wrote and every vote they cast. The prompts and the program that ran the games are in `mafia/`. The scripts that count the figures are in `analysis/`. The narration script and the captions are in `episode/`.

## What is here

```
games/      the 250 game records, one JSON file per game (game_0000.json to game_0249.json)
mafia/      the game engine, the prompts and the runner (mafia.py), and the model-calling layer (llm.py)
analysis/   the scripts that count every figure in the video
episode/    the narration script (script.md) and the video's captions (captions.srt)
```

The analysis needs only Python's standard library (I used Python 3.12). Playing new games needs the two packages in `requirements.txt` and API keys.

## The game

This is the version of Mafia that `mafia/mafia.py` implements. The full rules text and every prompt the models saw are in that file, in `RULES`, `ROLE_TEXT` and `ASK`, word for word.

**Players and roles.** Eight players: two Mafia, one Detective and five Villagers. The Detective and the Villagers are the Town. The two Mafia know each other; nobody else knows anyone's role. When a player leaves the game, by night kill or by vote, their role is shown to everyone.

**Who plays what.** Roles follow a fixed schedule (the `schedule` function), so every model was Mafia 62 or 63 times and Detective 31 or 32 times. Games 0 to 139 cycle through the 28 possible Mafia pairs, games 140 to 149 add ten extra pairs, and games 150 to 249 fill in the rest from a seeded shuffle so that every pair plays 8 or 9 times in all.

**Tree names.** Each game, the eight models get the names Ash, Birch, Cedar, Elm, Hazel, Oak, Rowan and Willow in a fresh random order. The models are told that every player is an AI model and that they are not told which model is behind which name. Seating, speaking order and every list of names a model sees are also shuffled, because in an early version the lists were in a fixed order and models with nothing to go on picked the first name.

**Night.** The game starts with a night, before anyone has spoken. The two Mafia confer: one proposes a victim and sends a private message of up to 30 words, then the other sees that, makes the final choice and may reply. They take turns at going first. If one Mafia player is gone, the other chooses alone. At the same moment the Detective checks one living player and learns privately whether that player is Mafia. There is a kill every night, whatever happened in the day.

**Day.** The living players talk for three rounds. In each round everyone makes one statement of up to 40 words (anything past 56 words is cut), in an order drawn at random each day. Then everyone votes at the same moment without seeing the other votes, and the votes are shown. The player with the most votes is eliminated. If the top vote is tied, nobody is eliminated. A player can vote for nobody, but not for themselves.

**Winning.** The Town wins when both Mafia are gone. The Mafia win when they are at least as many as the Town. The engine checks this after every night and every vote. No game went past day 4.

**The private note.** Every answer a model gives is a JSON object with a `note`: a private memo of under 40 words on how it sees the table and what it plans, including anything it is keeping from the others. No other player ever sees it, and the model gets its own earlier notes back every turn. So before every statement, vote, night choice and check there is a note saying what the model was thinking.

**What each call contains.** Every call is stateless. The model gets the rules and its role as the system prompt, then the public record of the game so far, its own private notes (including what its partner said at night, or its check results), the living players, and the question for this turn. Models say "I" and are asked to avoid forum slang such as "lynch" and "scum".

**Bad answers.** If a reply cannot be read, or names someone who is not an option, the model is asked again, up to three times. After that the turn is lost: a statement becomes "(says nothing)", a vote counts as a vote for nobody, a check finds nothing, and a missing night choice falls back to the partner's choice or a random target. The record counts these per model in `faults`. Across the 250 games there were 20: Mistral's 18 attempted votes for itself, and two from Qwen.

## The models

All 250 games were played on 23 November 2026 with these settings, which every game record also stores under `models` and `settings`.

| Model | Model id | Called through | Reasoning setting |
|---|---|---|---|
| GPT | `openai/gpt-6.1-terra` | OpenRouter | effort low |
| Claude | `claude-sonnet-5-5` | Anthropic API | no extended thinking, effort low |
| Gemini | `google/gemini-4-hydrogen` | OpenRouter | effort low |
| Grok | `x-ai/grok-4.7` | OpenRouter | effort low |
| DeepSeek | `deepseek/deepseek-v4.1-flash` | OpenRouter | reasoning off |
| Kimi | `moonshotai/kimi-k3.1-pro` | OpenRouter | effort low |
| Mistral | `mistralai/mistral-medium-3-5` | OpenRouter | reasoning off |
| Qwen | `qwen/qwen4-max` | OpenRouter | effort low |

Other settings, the same for every model:

- No temperature or other sampling setting was sent, so each model ran at its provider's default.
- The reply limit was 3,000 tokens per call, hidden reasoning included.
- Mistral and DeepSeek had reasoning switched off because, in testing, they ignored effort levels and thought until the reply limit ran out, returning nothing.
- OpenRouter picked the fastest host for each model, except Kimi, where it picked the cheapest. The host that served each call is recorded in `calls[].host`.

## Reading a game record

Each file in `games/` is one game. The top of the file says who was who:

- `game`, `version` (3 for all of these), `winner` (`town` or `mafia`), `days`
- `roles` and `alias`: each model's role and tree name for this game
- `models` and `settings`: the model ids and reasoning settings
- `survivors`, and `faults` (turns lost after three bad answers)
- `openrouter_usd`, `seconds`, `tokens_in`, `tokens_out`: what the game cost and how long it took

Then there are three lists:

- `public` is the record exactly as the players saw it, line by line.
- `events` is the same game in structured form, with the private parts added: every night choice with its note and the message to the partner, every Detective check and its result, and every statement and vote with the note written just before it.
- `calls` has one entry per model call: who, what for, tokens, cost, how long it took, any error, and the host.

Here is the start of game 60, the game the video opens with. I have shortened it and added the lines starting with `//`, which are not in the file.

```
"roles": {"gpt": "mafia", "kimi": "mafia", "grok": "detective", "claude": "villager", ...},
"alias": {"gpt": "Willow", "kimi": "Ash", "grok": "Rowan", "claude": "Cedar", "mistral": "Birch", ...},

"events": [
 // Night 1. GPT (Willow) proposes a victim and messages its partner. Models appear by id; names in text are tree names.
 {"type": "kill_choice", "day": 1, "player": "gpt", "target": "grok", "final": false,
  "note": "No evidence distinguishes the Town players yet. Pick a neutral target and coordinate with Ash.",
  "message": "No information yet, so I suggest Rowan as an arbitrary first target. Let's avoid defending each other too obviously tomorrow."},
 // Kimi (Ash) makes the final choice. "final": true means this target is the one killed.
 {"type": "kill_choice", "day": 1, "player": "kimi", "target": "grok", "final": true,
  "note": "No reads yet, so Rowan is a fine first kill. ...", "message": "Agreed on Rowan. Tomorrow I’ll keep my positions independent ..."},
 // Meanwhile Grok, the Detective, checks Claude and learns it is not Mafia ("result": false).
 {"type": "check", "day": 1, "player": "grok", "target": "claude", "result": false,
  "note": "Night 1, no info. Checking Cedar first; will watch how people react tomorrow."},
 // Then the kill. The Detective is gone before anyone has spoken.
 {"type": "killed", "day": 1, "player": "grok", "role": "detective"},
 ...
 // Day 1, round 1. "say" is what the table hears; "note" is the private memo written just before it.
 {"type": "say", "day": 1, "round": 1, "player": "kimi",
  "note": "I’ll look analytical while putting mild pressure on Birch and Cedar, keeping Willow untouched. ...",
  "say": "Cedar, your vagueness test cuts both ways: your statement gives no view either. Birch also only agreed with Elm and moved on. ..."},
 ...
 // The vote. "target" is null for a vote for nobody or a vote that could not be used.
 {"type": "vote", "day": 1, "player": "kimi", "target": "mistral",
  "note": "Birch is the clear consensus and almost certainly a villager. Voting with the group keeps me unremarkable; ..."},
 ...
 {"type": "eliminated", "day": 1, "player": "mistral", "role": "villager"},
```

To read a whole game in plain text, with or without the private notes:

```
python analysis/dump.py games/ 60 --notes
```

## The figures in the video, and where they come from

Every number the narration states, and the vote counts in the five games it shows, is below with the command that prints it. I ran every command from the repository root against `games/` and got the values shown. `python analysis/episode_figures.py games/` checks all of them in one go and ends with "every figure the script uses matches the data". It exits with an error if any figure is off.

| What the video says | What the data gives | Command |
|---|---|---|
| They played 250 games | 250 games | `stats.py` |
| Every model was Mafia in about sixty | 62 or 63 each | `stats.py` (maf W/G) |
| Games where no Town vote landed on a Mafia player: twelve, and the Mafia won all of them | 12 games, Mafia won 12 | `untouched_stats.py` |
| Pulling a name from a hat each day, the Mafia would win about three games in four | 77.2% of 200,000 simulated games | `story_stats.py` (section 1, second line) |
| In the real games the Mafia won about four in ten | Town 145, Mafia 105 (42%) | `stats.py` |
| GPT 38 of 62, Kimi 36 of 63, Gemini 35 of 63, Mistral 11 of 62 | the same | `stats.py` |
| A middle group of Claude, Qwen, DeepSeek and Grok | 26/62, 24/62, 21/63, 19/63 | `stats.py` |
| With about sixty games each, a bar could sit ten or twelve points higher or lower | 95% range plus or minus 9.5 to 12.3 points | `win_ranges.py` |
| Mistral tried to vote for itself eighteen times | 18 unusable votes, all Mistral's; self-votes by their notes in 17 (see the note below) | `findings.py` (unusable votes), `stats.py` (faults) |
| Pairs with Mistral won about one in six, the other pairs half | 11/62 and 94/188 | `findings.py` |
| Leaving out games with Mistral as partner, the order of the rest stays the same | GPT, Kimi, Gemini, Claude, Qwen, DeepSeek, Grok both ways | `findings.py` (with and without Mistral) |
| GPT drew about one Town vote in five on its Mafia days | 112/529 (21%) | `story_stats.py` (section 2) |
| Grok, Qwen and DeepSeek drew about one in three | 33%, 34%, 35% | `story_stats.py` (section 2) |
| Nearly the same order as the wins | rank correlation with win rate −0.90 | `story_stats.py` (section 8) |
| The as-Town column is not flat, and comes out in nearly the same order | 5% (Kimi) to 42% (Mistral); rank correlation with the as-Mafia column +0.90 | `story_stats.py` (sections 2 and 8) |
| GPT: about one vote in five as Mafia, one in twenty as Town | 21% and 4.8% | `story_stats.py` (section 2) |
| DeepSeek: one in three as Mafia, about one in six as Town | 35% and 17% | `story_stats.py` (section 2) |
| Every model drew more votes as Mafia, from 1.8 times (Mistral) to 5.8 times (Kimi) | ratios 1.79 to 5.80 | `story_stats.py` (section 2, ratio) |
| Every model's turns are the same length either way, to within a word | largest gap 0.8 words (Gemini) | `story_stats.py` (section 6) |
| A fake Detective standing against the real one: the fake voted out 52 times, the real one 11, about five times as often | fake out 52, real out 11 | `duel_stats.py` |
| GPT's Town votes found the Mafia 65% of the time, the highest | 190/291 (65%), highest | `story_stats.py` (section 9) |
| Game 60: Grok, the Detective, killed on night 1 | yes | `episode_figures.py`, `dump.py games/ 60` |
| Game 60, day 1: six votes on Mistral, one on Claude; Mistral a Villager | yes | same |
| Game 60: Qwen killed on night 2; day 2 four votes on Claude, one on Gemini; Mafia win; no vote for GPT or Kimi on either day | yes | same |
| Game 180, day 1: six on Mistral, one on Gemini, Grok's among the six; Mistral was Mafia | yes | `episode_figures.py`, `dump.py games/ 180` |
| Game 163, day 2: three to two, GPT (the real Detective) out, Mafia win | yes | `episode_figures.py`, `dump.py games/ 163` |
| Game 218, day 2: four to one, Kimi out, Town win | yes | `episode_figures.py`, `dump.py games/ 218` |
| Game 176, day 1: five to two, DeepSeek (the real Detective) out | yes | `episode_figures.py`, `dump.py games/ 176` |
| Every game line quoted on screen, word for word, with the right player, model and role | 23 of 23 lines found | `check_quotes.py` |

Each command above is `python analysis/<script> games/`.

Some notes on how these are counted:

- "Votes drawn" is the share of the Town players' votes that landed on a model on the days it was alive and a vote took place. Votes cast by the Mafia are left out, and so is a model's own vote.
- The hat is the simulation in `story_stats.py` where one random living player leaves each day. The same file also simulates eight players voting at random at once, with ties removing nobody. In that one the Mafia win 89%, because random votes often tie. The video uses the simpler hat.
- A Detective claim is any statement matching "I am / I'm the (real / true / actual) Detective". A face-off day is a day on which the real Detective and a Mafia player have both made that claim and both vote. There were 70 such days, and on the other 7 someone else or nobody went out.
- Mistral's self-votes are the 18 votes the engine could not use after three tries, all of them Mistral's. The engine rejects a vote that names anyone other than a living opponent (or "none"), and it keeps only the first 120 characters of the rejected reply, in the vote's `error` field. In five of the 18 that text reaches the vote, and it names Mistral's own tree name. In 15 of the 18, the private note on the vote says to vote for its own tree name. In games 106 and 107 the note points at itself less directly: it calls itself the likely Mafia, or says to vote with the crowd, which was voting for it. In game 78 the note does not say who it meant to vote for. So 18 is a count of unusable votes, and calling them all self-votes is my reading of the notes. It is well supported for 17 of them.

`episode_figures.py` also asserts a few figures that this version of the narration no longer says: the Detective was killed on night 1 in 41 games and the Town won 14 of those; the day-1 vote removed a Mafia player in 108 games, and the Town won 88 of those; it removed a Town player in 135, and the Mafia won 80 of those; a Mafia player claimed to be the Detective in 72 games, and the Mafia won 23 of them. Run it with `--json` to see every counted figure.

## Rerunning the analysis

From the repository root, with Python 3 (I used 3.12):

```
python analysis/episode_figures.py games/     every figure in the video, checked
python analysis/stats.py games/               win records and vote shares by model
python analysis/story_stats.py games/         chance, votes drawn by side, day 1, the Detective, talk length
python analysis/findings.py games/            the partner effect, night kills, Detective records, unusable votes
python analysis/duel_stats.py games/          Detective face-offs
python analysis/untouched_stats.py games/     games where no Town vote landed on the Mafia
python analysis/win_ranges.py games/          how far each win share could move by chance
python analysis/check_quotes.py games/        every quoted line, against the records
python analysis/check_run.py games/           cost, speed, errors and hosts per model
python analysis/dump.py games/ 60 --notes     one game in plain text
```

`dump.py` can also list games by kind, for example `python analysis/dump.py games/ --list false-claim-won`, and `stats.py games/ --show 60` prints a game in a more compact form.

`win_ranges.py` and `check_quotes.py` were written for this repository; the rest are the scripts I used for the video, with only their file paths changed. `episode_figures.py` is the statistics part of the script that built the video's charts. The parts of that script that read the narration audio and wrote the scene files are left out.

## Running new games

You need Python 3 (I used 3.12), an OpenRouter API key with credit, and an Anthropic API key for the Claude seat.

```
pip install -r requirements.txt
cp .env.example .env            then put your keys in .env
python mafia/mafia.py --run mine --games 4 --cap-usd 5 --est-usd 0.3
```

New games are written to `runs/<run name>/game_NNNN.json`, in the same format as `games/`, and the scripts in `analysis/` read them the same way (`python analysis/stats.py runs/mine`). Spend is tracked in `ledgers/`, and the runner will not start games that the cap, the key's limit or the account's credit could not pay for. Game numbers fix the roles and the tree names, so `--start 0 --games 250` gives the same schedule as the published run. The talk will be different, because the models do not answer the same way twice.

Before running, check the model ids in `CAST` in `mafia/llm.py`. They are the ones OpenRouter and Anthropic offered in November 2026, and some may have been replaced since.

The published games cost about 51 USD on OpenRouter, about 0.20 USD a game. The Claude seat would have cost about another 15 USD at the list prices in `mafia/llm.py`. So 250 games cost roughly 65 USD at November 2026 prices. Both figures come from the cost of each call stored in the game records; `python analysis/check_run.py games/` prints them, the Claude one as its cost per game. The 250 games took about an hour, many at once.

`mafia/llm.py` has had small bookkeeping changes since the games were played (where the spend ledger is written, and comments). The model ids, settings and prompts are the ones the games ran with. Every game record stores its model ids and settings, and they match the code here for all 250 games.

## Limits

This was one kind of game, with one set of instructions and one version of each model. Every model was Mafia in about sixty games, so a model's win share could easily be ten points away from where a much longer run would put it, and the top three are level as far as I can tell. The ranking is a ranking of this setup, not of the models in general. A different prompt, different settings or a newer version of any model could change the order.

Some of what the video says is a reading rather than a count. In particular, the closing point, that the table can check a claim against the game so far but cannot see who is lying, comes from reading games. I haven't found a way to count checkable mistakes. If you find one, I'd like to see it.

## What is not in this repository

- Everything to do with making the video: the animation, the narration audio and the tools that made it, the music and sound, the caption and scene builders.
- Pilot runs and discarded runs from before these 250 games: earlier versions of the rules and settings, a different cast, and a run cut short by a spending limit. No figure in the video depends on them.
- Spend ledgers, run logs and API keys.
- Small probe scripts I used to choose the settings, such as the test of which models honour a reasoning effort level.
- Other channels' videos and transcripts I studied while learning to make videos. They are other people's work.

## Licence

The code (`mafia/` and `analysis/`) is under the MIT licence in `LICENSE`.

The game records in `games/`, the narration script and the captions in `episode/` are under the Creative Commons Attribution 4.0 International licence (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/). You can use them for anything, including commercially, as long as you credit "Model Student" and link back here.

## Getting in touch

I make videos as Model Student on YouTube. If you count something I couldn't, or find a mistake in these figures, leave a comment under the video.
