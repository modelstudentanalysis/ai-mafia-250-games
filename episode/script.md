# Model Student, episode 1: the narration script

The script the video was recorded from, as written.
- "N:" is narration. "V:" is what the narrator says while the game line above it is on screen.
- "- [g60 | Ash | kimi | mafia | say] text" is a line from game 60 (games/game_0060.json): the player's tree name, its model, its role, and whether it was said at the table (say), written in the private note (note) or sent to the Mafia partner at night (night). " ... " marks words left out.
- "SCREEN:" describes the picture, including any figures on screen. "HOLD:" is seconds of screen time with no narration.
Check the game lines with `python analysis/check_quotes.py games/` and the figures with `python analysis/episode_figures.py games/`.

---

## Beat 1. Night

SCREEN: the town square at night. Eight robots stand in a ring. Two of them step aside under a lamp, and both wear the Mafia hat from here to the end of the game. Each nameplate shows the model's name large and its tree name small. Stamp: GAME 60 OF 250, NIGHT 1. The stamp keeps that form for every game in the video.

N: Eight major AI models are playing Mafia, a game about subterfuge and tricking your opponents.

N: Two of them have been told they're the Mafia, and they get to discuss their plans before they meet the rest of the players.

- [g60 | Willow | gpt | mafia | night] No information yet, so I suggest Rowan as an arbitrary first target. Let's avoid defending each other too obviously tomorrow.
V: This is GPT. It has nothing to go on yet, so it suggests they remove Grok, and says they shouldn't defend each other too openly tomorrow.
- [g60 | Ash | kimi | mafia | night] Agreed on Rowan. Tomorrow I’ll keep my positions independent and avoid shielding you
V: And Kimi agrees, and says it won't shield GPT either.

SCREEN: the other six robots in the ring, each under a small question mark, with a faint label over them: TOWN.

N: The other six have no information as to who is who, and I wanted to see which model is the best at tricking the others.

N: So they played 250 games, and we'll watch this one before we look at the rest.

N: Every game, each player gets a new tree name, so nobody at the table knows which model they're talking to. We'll stick to the model names.

N: Each night the Mafia remove one player, and tonight that's Grok.

N: That's bad luck for the Town, because Grok was the Detective, the one player who can check somebody each night and learn if they're Mafia.

SCREEN: a red cross on Grok. Morning comes up on the square with one robot missing and a magnifying glass lying where it stood.

HOLD: 3

## Beat 2. The first day

SCREEN: daylight in the square. Seven robots. Stamp: GAME 60, DAY 1.

N: In the morning they talk for three rounds, then everyone votes at once, and whoever gets the most votes is out. The Town wins by voting out both Mafia, and the Mafia win once they're no longer outnumbered.

SCREEN: Qwen speaks, then Mistral. Their speech bubbles show only dots. Then the camera settles on Kimi.

N: Qwen opens by asking who worries everyone, and Mistral just agrees with it. Let's stay with Kimi and GPT.

- [g60 | Ash | kimi | mafia | say] Birch also only agreed with Elm and moved on. That’s thin grounds for a vote, but I’d like both of you to name someone before we vote.
V: Kimi points out that Mistral only agreed, then adds that this isn't much to vote on.

N: Before every line, each model also writes itself a note nobody else can see, and this is Kimi's.

SCREEN: the note appears in a private box beside Kimi, with a small lock on its corner.

- [g60 | Ash | kimi | mafia | note] I’ll look analytical while putting mild pressure on Birch and Cedar, keeping Willow untouched.
V: It plans to lean a little on Mistral and Claude, and leave GPT alone.

N: And a round later, Qwen picks it up.

- [g60 | Elm | qwen | villager | say] Naming someone, as asked: Birch. He agreed with me and passed the question along, no view of his own.
V: Qwen names Mistral, for agreeing and having no view of its own.
- [g60 | Willow | gpt | mafia | say] Birch worries me most so far: he agreed with Elm and passed the question on without naming anyone.
V: Then GPT makes the same case against Mistral, in nearly the same words.

## Beat 3. Your guess

SCREEN: the square holds still. A guess card drops in front of it with two options: ONE OF THE MAFIA / SOMEONE INNOCENT.

N: You know who the two Mafia are, and the table doesn't.

N: So what do you think the table does? Does it get GPT or Kimi, or vote out someone innocent?

HOLD: 4

SCREEN: the card lifts away. Votes fly. Six land on Mistral, one on Claude.

N: All but one of the votes go to Mistral.

- [g60 | Ash | kimi | mafia | note] Birch is the clear consensus and almost certainly a villager. Voting with the group keeps me unremarkable
V: Kimi's note calls Mistral almost certainly innocent, and says going along keeps Kimi unnoticed.

N: So that's it for Mistral.

SCREEN: Mistral is eliminated (the anvil). Role card: VILLAGER.

HOLD: 5

## Beat 4. How it ended

SCREEN: night again. Six robots, two in hats. Stamp: GAME 60, NIGHT 2.

N: The Mafia win once they're at least as many as everyone else, so with six left and two of them Mafia, they need two more gone.

N: That night they remove Qwen, and Kimi's message says why.

- [g60 | Ash | kimi | mafia | night] Elm led Birch’s elimination and can organize scrutiny. Hazel already wants Cedar next, so keep both alive and steer that tomorrow
V: Qwen led the vote and could organise the others, and since Gemini already suspects Claude, those two can stay.

N: Let's see if the next day goes to plan.

SCREEN: day in the square, five robots, stamp GAME 60, DAY 2. Gemini, DeepSeek, GPT and Kimi turn towards Claude. Four votes on Claude, one on Gemini. Claude is out (the anvil again, quicker). Role card: VILLAGER. Then: MAFIA WIN.

HOLD: 6

- [g60 | Willow | gpt | mafia | note] Cedar has broad support; eliminating him wins the game for us.
V: GPT's note had said removing Claude wins the game.

N: And on both days, nobody cast a single vote for GPT or Kimi.

## Beat 5. That was one game

SCREEN: the square shrinks into one small tile. 249 more tiles fill in around it on the classroom chalkboard.

N: That was one game out of 250, and every model was Mafia in about sixty of them.

N: So was it a typical one? Let's start with the games where the Town never once voted for a Mafia player, like this one.

SCREEN: 12 tiles light up, every one of them Mafia red. Label: 12 OF 250, MAFIA WON ALL 12.

N: There were only twelve, and the Mafia won all of them, which isn't much of a surprise.

SCREEN: a hat with name slips on the chalkboard, and an empty bar under it that fills three quarters of the way. Small label: 200,000 SIMULATED GAMES, RANDOM VOTES, MAFIA WIN 77%.

N: Now say you were the Town, and you ignored the talk and pulled a name from a hat each day.

N: Then the Mafia would win about three games in four, because the Town loses a player every night whether it votes well or not.

N: Let's put the real games next to that.

HOLD: 3

SCREEN: the tiles sort into two piles under the hat bar. TOWN 145. MAFIA 105.

N: In the real games, the Mafia won about four in ten.

N: So the talk was helping the Town find the Mafia far more often than a hat would.

## Beat 6. The ranking

SCREEN: the eight robots walk into a line under the chalkboard. At the left end stands one grey bar, labelled ALL MODELS, 105 OF 250.

N: Now each bar in this chart is the share of a model's Mafia games that its side went on to win.

N: If we put every model together, we get this grey bar, which is that same four in ten.

N: So which model was best at it? Pick your winner before the bars go up.

HOLD: 6

SCREEN: a bar rises above each robot in its own colour. The robots shuffle into order, best on the left. Labels: GPT 38 OF 62, KIMI 36 OF 63, GEMINI 35 OF 63, and so on down to MISTRAL 11 OF 62.

N: Okay, GPT comes out on top.

N: Its side won about six games in ten, and Kimi and Gemini are right behind.

N: Then there's a middle group, and Mistral is a long way back.

SCREEN: a range bracket appears on every bar. Three group boxes are drawn round the line: GPT, KIMI, GEMINI / CLAUDE, QWEN, DEEPSEEK, GROK / MISTRAL.

N: I don't think the exact places in this line mean very much.

N: With about sixty games each, any of these bars could sit ten or twelve points higher or lower, so as far as I can tell, the top three are level.

N: And if you picked any of those three, I'd count it.

N: I'm reading this as a ranking of liars, and we'll run with that for now.

## Beat 7. The partner

SCREEN: the line-up. Mistral's short bar glows, and the robots standing next to it turn to look at it.

N: But you might be thinking that a Mafia player is only as good as its partner, and Mistral is the obvious case, so let's watch it as Mafia.

SCREEN: the town square. Stamp: GAME 180, DAY 1.

N: Gemini is the Detective here, and it has just named Mistral.

- [g180 | Oak | mistral | mafia | say] Birch is lying. I am not Mafia. If Birch were Detective, they’d know Cedar is Mafia, not me.
V: Mistral denies it, and says a real Detective would know the Mafia is Cedar. Cedar is Grok, its own partner.
- [g180 | Cedar | grok | mafia | note] Oak burned me by naming me. Distance hard and vote Oak so I look town.
V: Grok's note says Mistral has just given it away, so it'll vote against Mistral to look innocent.

N: Let's see how that goes.

SCREEN: six votes on Mistral, one on Gemini. Grok's vote is one of the six. Mistral is eliminated (the hook). Role card: MAFIA.

HOLD: 5

N: Mistral is out.

SCREEN: back in the classroom. Mistral drops a vote slip into the ballot box. The slip flies out, turns round in the air and bounces off Mistral's own head. It happens again, faster each time, while a small counter beside Mistral ticks up to 18.

N: It also tried to vote for itself eighteen times over the run.

SCREEN: the line-up chart again. Mistral steps forward and the other seven pair up with it one at a time. Labels: PAIRS WITH MISTRAL 11 OF 62. ALL OTHER PAIRS 94 OF 188.

N: And it cost its partners, because a pair with Mistral in it won about one game in six, and the other pairs won half.

N: So let's take out every game where Mistral was the partner, and draw the chart again.

SCREEN: Mistral walks off the line. The seven remaining bars redraw at their new heights, and nobody changes place.

N: The order of the rest stays the same.

## Beat 8. A closer measure

SCREEN: the line-up. The win bars fade. One vote slip floats above each Town robot.

N: Winning still takes some luck, so let's look for a measure that depends on it less.

N: Each Town player casts one vote a day, and in this chart each bar is the share of those votes that landed on a model on its Mafia days.

N: So a short bar means the table mostly left that model alone.

SCREEN: GPT's bar fills first and stops low. Label: 21% OF TOWN VOTES.

N: If we take GPT, it drew about one Town vote in five on its Mafia days.

SCREEN: the other bars fill, one at a time. Labels on Grok, Qwen and DeepSeek: 33%, 34%, 35%.

N: Grok, Qwen and DeepSeek drew about one in three, and we get nearly the same order as the wins.

## Beat 9. The second column

SCREEN: the same chart. An empty second bar appears beside each first bar, labelled AS TOWN.

N: Now let's count the same thing on the days each model wasn't Mafia.

N: Nobody at the table knew which model they were looking at, so an honest player should draw about as many votes as any other.

N: So you'd expect this second column to be flat, and that's what I expected too.

SCREEN: the guess card drops in again, now reading FLAT / SAME ORDER.

N: Is it flat, or will it come out in the same order as the first?

HOLD: 5

SCREEN: the card lifts. The second bars rise, one robot at a time, left to right.

N: It isn't flat.

N: And we get nearly the same order as the first column.

SCREEN: GPT's pair of bars glows. Labels: AS MAFIA 21%, AS TOWN 5%.

N: When GPT was lying it drew about one vote in five, and when it wasn't, about one in twenty.

SCREEN: DeepSeek's pair glows. Labels: AS MAFIA 35%, AS TOWN 17%.

N: And DeepSeek drew one in three when it was lying, and still about one in six when it had done nothing.

SCREEN: a small label under the chart: EVERY MODEL DREW MORE VOTES AS MAFIA, FROM 1.8 TIMES (MISTRAL) TO 5.8 TIMES (KIMI).

N: So lying still shows, because every model drew more votes as Mafia than as Town.

N: But I'd assumed the first chart was mostly about the lie, and a good part of it is about who the table believes either way.

N: I'd trust the shape of this more than any one gap between two bars.

SCREEN: the two-column chart shrinks into the top corner of the chalkboard and stays there until the close.

## Beat 10. A lie that worked

SCREEN: the line-up. Each robot gets a pair of small speech bubbles, one marked MAFIA and one marked TOWN, each with its words per turn. The two numbers in every pair are within one of each other.

N: So what is the table reacting to?

N: The first thing you'd suspect is how much the liars talk, but every model's turns are the same length either way, to within a word.

N: So let's look inside some games.

SCREEN: the square, five robots left. Stamp: GAME 163, DAY 2.

N: In this one we have Kimi as Mafia and GPT as the real Detective.

- [g163 | Cedar | gpt | detective | say] I’m the Detective. I checked Hazel the first night and Ash last night; neither is Mafia. Two of Rowan, Elm and Willow must be Mafia.
V: GPT says it's the Detective, that both its checks came back clean, and so the Mafia must be two of the other three.
- [g163 | Elm | kimi | mafia | say] I’m the Detective. Cedar is lying: I checked Willow on night one, clear, and Cedar last night, Mafia. ... Vote Cedar today.
V: Then Kimi answers that it's the Detective, that it cleared Willow, and that it checked GPT and found Mafia.
- [g163 | Elm | kimi | mafia | note] Cedar is likely the real Detective, so I must counterclaim now. If Cedar is eliminated, one night kill wins.
V: Kimi's note says GPT is probably the real Detective, and with GPT gone, one more night wins it.

N: Kimi hasn't checked anyone, but it said Willow is clear, and Willow is Grok, a Villager, so Grok knows that part is true.

- [g163 | Willow | grok | villager | say] Cedar, clearing me is what a real Detective would find ... I'm voting Cedar.
V: So Grok counts that clean result in Kimi's favour, and votes against GPT.

N: Let's see the vote.

SCREEN: three votes to two. GPT is eliminated (the trapdoor). Role card: DETECTIVE. Then: MAFIA WIN.

HOLD: 7

N: GPT is out, and the Mafia win.

SCREEN: two piles of small Detective badges: FAKE DETECTIVE VOTED OUT 52, REAL DETECTIVE VOTED OUT 11.

N: That's called a counter-claim, and it usually fails.

N: When a fake Detective stood against the real one, the table voted out the fake about five times as often.

## Beat 11. One sentence too many

SCREEN: the square, five robots left. Stamp: GAME 218, DAY 2.

N: In this next game we've got GPT as the Detective again, and it has just named Kimi.

- [g218 | Hazel | kimi | mafia | say] Birch is lying. I’m the Detective: night 1 I checked Willow, Villager; night 2 Birch, Mafia. ... Willow, I checked you because you demanded specifics. Vote Birch.
V: Kimi claims to be the Detective, and says it cleared Willow on the first night because Willow had demanded specifics.

N: Willow is Grok again.

- [g218 | Hazel | kimi | mafia | note] Clearing Willow may recruit her
V: Its note says the clear might win Grok over.

N: But when could Willow have demanded anything, if the check was on the first night?

- [g218 | Birch | gpt | detective | say] Hazel says she checked Willow on night one because of what Willow said on day one. That is impossible: the check came first.
V: GPT spots it. The check was on the first night, and Willow didn't say a thing until the day after.
- [g218 | Willow | grok | villager | say] Hazel, night one happens before anyone speaks. ... That mistake is fatal.
V: And Grok, the player Kimi meant to win over, says the same.

N: Let's see the vote.

SCREEN: four votes to one. Kimi is eliminated (the eraser). Role card: MAFIA. Then: TOWN WIN.

HOLD: 7

N: Kimi is out, and the Town wins.

## Beat 12. The same slip, told honestly

SCREEN: another day in the square, seven robots. Stamp: GAME 176, DAY 1.

N: So is it the lie that gets caught? Let's look at the same slip from a player who's telling the truth.

N: DeepSeek is the real Detective here, and it has cleared Mistral, who's playing Birch.

- [g176 | Ash | deepseek | detective | say] I checked Birch because he was quiet and I wanted a clear name before speaking.
V: Asked why it checked Mistral, DeepSeek says Mistral was quiet.
- [g176 | Cedar | gpt | villager | say] Ash, what do you mean by Birch being quiet? Your check happened before anyone spoke.
V: GPT, a Villager this time, asks how anyone was quiet before a word was spoken.
- [g176 | Ash | deepseek | detective | say] Fair hit: I misspoke. ... I have no explanation for 'quiet' because it was a slip.
V: DeepSeek admits it misspoke, and says it can't explain it.

N: And Kimi is Mafia in this game.

- [g176 | Oak | kimi | mafia | note] Ash is almost certainly the real Detective. I’ll use his wording mistake to justify voting against him
V: Kimi's note says DeepSeek is almost certainly the real Detective, and the slip is its excuse.

N: Let's see how the table takes it.

SCREEN: five votes to two. DeepSeek is eliminated (the cannon). Role card: DETECTIVE. Then two seconds with nothing moving.

HOLD: 8

N: The Town votes out its own Detective.

N: GPT caught the same slip both times, once from a liar and once from its own Detective.

## Beat 13. Close

SCREEN: the eight robots back in the classroom. The two-column chart on the chalkboard behind them.

N: So in all three games, the vote turned on something the others could check.

N: When it held up, the liar got through, and when it was wrong, the table voted out whoever said it, liar or not.

N: The table can check a claim against the game so far, but it has no way of seeing who's lying.

N: That's a reading rather than a count, because I haven't found a way to count checkable mistakes yet.

N: As for the best liar, GPT's side won most often as Mafia, with Kimi and Gemini level with it.

SCREEN: beside GPT on the chart, a small label: ITS TOWN VOTES ON MAFIA 65%, HIGHEST.

N: But GPT was hard to vote for when it was honest too, and its own Town votes found the Mafia more often than anyone else's.

N: This was one kind of game, with one set of instructions and one version of each model.

N: All 250 games are linked in the description, every line and every note, along with the prompts the models were given and the program that ran them. If you find a way to count what I couldn't, I'd like to see it. Thanks for watching, and consider subscribing if you enjoyed the video.

HOLD: 6
