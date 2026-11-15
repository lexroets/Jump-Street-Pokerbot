# Jump Street: Imperial AI Hack 2026 Poker Bot

Winning bot of Track 04 (Optiver, Jump Trading and AlgoSoc) at Imperial AI Hack 2026.

The task was a no-limit Texas hold'em bot that plays tables of 7 to 8 bots. Each bot is one Python file, standard library only, with a `class Agent` and 25 ms per decision. Results are scored in big blinds won per 100 hands (bb/100).

**The bot that won the final is [`bot.py`](bot.py)** (also saved as `versions/bot_v31.py`).

## Results

| Stage | Format | Result |
|---|---|---|
| Saturday counted rounds | 54 rounds, 1,000 hands each, mixed tables | 19th of 31 (+5.7 bb/100) |
| Sunday bucket table | 36 rounds, 1,000 hands each, same 8 bots | 2nd of 8 (+4.8 bb/100), qualified |
| Final | 8 bots, 5,000 hands | **1st** |

Our uploads played about 95,000 live hands across the weekend without a single error.

## How the bot plays

The final bot is built on our teammate's opponent-modelling engine. We then improved it round by round from live hand data.

**Core engine**
- **Hand strength.** A fast bitmask hand evaluator and Monte Carlo equity against each opponent's *estimated* range, not a random hand.
- **Opponent ranges.** Each seat's range is narrowed by its own history: how often it opens, 3-bets and shoves, plus the hands it has shown down.
- **Fold model.** The chance an opponent folds is estimated from the bet size, how committed they already are, the street, and whether they were the preflop raiser. The priors were fitted on about 40,000 real decisions from the Saturday rounds.
- **Every action is an expected-value choice.** The bot compares check, each bet size, call and raise using the equity and fold estimates, then picks the most profitable.

**Changes made from live hand data (biggest effect first)**

| Change | What the real hands showed |
|---|---|
| Fold one pair or less when our bet gets raised | We lost 25 of 31 such hands; folding was worth about +5 to +7.5 bb/100 |
| Fewer bluffs into the preflop raiser | Raisers fold only 23 / 44 / 60% to small / medium / large bets, much less than other players |
| 3-bet any two cards from the blinds against a proven folder | One opponent folded 98% of the time from the big blind |
| Small 4-bet against a 3-bettor who over-folds | One opponent folded 92% to 4-bets across 176 hands |
| Respect a tight player's all-ins and big turn/river bets | An opponent's big river bets were bluffs only 6% of the time |
| Re-read opponents who change bots mid-day | Two opponents switched strategy on Sunday; the bot's reads update from their latest hands |

Every opponent-specific read switches itself off if that player stops behaving that way. The bucket-table reads only activate when the seat layout matches that table, so they could not misfire in the final. For the 5,000-hand final, the time budget scales with table length so equity estimates stay at full quality throughout.

## Why it won
1. **A data loop between rounds.** After each round we downloaded our hand histories and measured where we lost chips and which opponents over-folded. We replayed the real hands through candidate bots to see exactly which decisions would change, and what those hands actually returned.
2. **Nothing went live untested.** Each candidate faced the live version in duplicate-deal tests (same cards, seats swapped) and on a simulated copy of our bucket table, with stand-in bots calibrated to the real opponents' statistics.
3. **Reliability.** A legality and timing fuzz test ran before every upload. Live timeouts auto-fold, so the bot stays far inside the 25 ms limit (99.9% of decisions take under 2 ms).
4. **Exploit only what was proven.** Changes targeted measured leaks and measured opponent tendencies, not general poker theory.

## Live results by version (Sunday bucket table)

| Version | Rounds | Main change | Average bb/100 |
|---|---|---|---|
| v15 | 1-14 | blind-defence 3-bets on the team engine | +9.6 |
| v24 | 15-21 | raise guard, Joca 3-bets, fewer bluffs into raisers | +15.0 |
| v25 | 22-25 | small 4-bets against FisherMen | +29.5 |
| v27-v28 | 26-34 | fixes for two opponents who changed bots | -16 |
| v31 | 35-36 + final | final-table safety, big-bet folds against 85p | won the final |

## Repository layout

```
bot.py              final bot (v31), the uploaded file
versions/           every uploaded version, v1 to v31
team/               teammates' bots and all experimental variants
team/fullhouse/     two teammate bots written for the Fullhouse engine (need eval7)
engine/             the tournament engine from the organisers' starter kit
local_sim.py        play bots against each other locally
tests/test_fuzz.py  legality and timing fuzz test on the real engine
tools/              evaluator, check_bot, replay, compare, calibration, original bot pipeline
tune/               parameter variants, simulated bucket table (tablec.py), real-hand replay (realdiff.py)
testbots/           opponent stand-ins calibrated to real players (testbots/tablec/ = our bucket table)
reports/strat/      duplicate-deal A/B harness (dup.py) and strategy experiments
analysis/           hand-history analysis scripts (standings, positions, bets, calls, leaks)
docs/KIT_README.md  organisers' starter-kit documentation (engine rules, state fields)
```

## Running it

Python 3.12 or newer, standard library only.

```bash
python3 tools/check_bot.py bot.py                    # static checks + smoke round
python3 tests/test_fuzz.py --seconds 60 --bot bot.py # legality and timing fuzz
python3 local_sim.py bot.py team/v15b.py --rounds 5  # local table, empty seats filled with house bots
python3 tune/tablec.py dup bot.py versions/bot_v15.py --tables 60   # A/B on the simulated bucket table
python3 reports/strat/dup.py bot.py versions/bot_v15.py --rounds 60 --procs 4 --field testbots/fish.py,testbots/lag.py,testbots/nit.py
```

Hand histories can be downloaded with `python3 fetch_hands.py --token YOUR_TEAM_TOKEN` or `sh tools/fetch.sh YOUR_TEAM_TOKEN`. They go into `hands/`, which is not committed. Never commit your token.

Real-hand tools (need downloaded hands):

```bash
python3 tune/realdiff.py versions/bot_v28.py bot.py hands/sunday_s1_r030.json   # decisions that change, with real outcomes
python3 tune/scout.py "Joca"                                                  # scouting sheet for one opponent
python3 analysis/table_standing.py hands/sunday_s1_r0*.json                  # table standing, our results by seat
```

## Team
Jump Street, Imperial College London.
