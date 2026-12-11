# Design notes

## How I approached it

I didn't start with a solution. I first measured the problem on the unmodified code, then turned each claim into
a failing test (commit `ead1c49`). Only after that did I choose a fix. Before any code, the plan was reviewed by
several AI reviewers. I then checked each implementation commit myself: I read the diff and ran the tests on the
exact commit.

The measurement changed my view of the problem. I expected the main failure to be a long list confusing the
model. The root cause turned out to be missing evidence: an agent's name is the only thing the model sees, so
even with 2 agents upstream chose the right agent for an old reminder in only 20 of 33 trials. List growth then
compounds it. The same score falls to 11 of 33 at 10 agents, and input tokens reach 157,300 per request at 500.
So the fix has two jobs:

1. **Bound the cost:** always show a fixed number of agents.
2. **Show the right agent with the evidence needed to choose it.**

## Choices and alternatives

| Option | Why not, or why |
|---|---|
| Show the N most recent agents | It bounds cost, but the right agent is shown in only half the offline checks (22/44) and live routing decisions stay at 43% (226/528). Ambiguous requests still change a reminder before asking in 48 of 132 trials. The old agent that holds the work is exactly the one that falls out. Kept as a baseline. |
| Embedding search over descriptions | The OpenPoke author's explainer suggests it. At a few hundred agents it needs no vector store: precomputed vectors and a linear scan would do. I chose to measure keyword ranking with reminder evidence first because it needs no new dependency. The search-rescue set shows where that stops working: 0 of 24 paraphrased reminders found. Semantic search is the next step there (see Known weaknesses). |
| Cluster or archive dormant agents | An agent that only fires a weekly reminder looks dormant, so archiving would hide exactly the agents that own long-running reminders. |
| **Rank with evidence, cap the list, add search** | Chosen. Reminders are the strongest evidence of ownership, so they rank first, followed by keyword overlap with name and purpose, then recent use. Search covers what the list misses, and a separate create tool stops accidental duplicates. |

Smaller decisions:

- **Names stay the key.** Moving to IDs would migrate logs and SQLite owners for no gain in this task. The
  directory adds a purpose and a last-use time next to each name, and collisions are detected at creation.
- **Reminder lookup is read-only and owner-labelled.** The prompt shows which agent owns a matching reminder.
  Only that agent can change it, and the runtime enforces this, not the prompt.
- **One rule for every roster size.** An early version special-cased small rosters to pass a size test, and I
  removed it. With 2 agents the roster is now about 200 B larger than upstream's (278 B against 73 B, in
  [offline-8d87877.md](evals/results/offline-8d87877.md)), a cost I accept for one rule everywhere.

## Known weaknesses and next steps

- **Look-alike new tasks.** Showing each agent's purpose makes an old agent with a similar topic more tempting
  for new work: 25 of the fix's 30 live misses are of this kind. Two next steps: tell the model that reuse
  requires continuing that agent's work, not just sharing its topic; and rank by similarity to the agent's
  recent work, not only its first instruction.
- **Ambiguity marked in code.** The list now shows how many reminders match for each agent, but the model still
  decides whether to ask. All 5 remaining early changes came from one case, "pickup" against "pick up". Next:
  normalise common word forms, and refuse a change in code while two candidate records match.
- **Paraphrases with no shared words.** Offline, 4 of 44 checks miss for this reason, for example "landlord"
  versus "Ottawa lease". Embeddings over each agent's purpose and recent activity log are the natural addition,
  measured with the same evaluator.
- **Search as the safety net.** In the main run the right agent was almost always among the 8 shown, so the
  model searched in only 6 of 528 trials. A dedicated set hides the agent behind a paraphrase: the fix searched
  in 31 of 48 trials but found the agent in only 7 of 42, because it searches with the user's words. In the four
  direct reminder cases it found 0 of 24, asked in 23 and paused an unrelated reminder once. Two fixes follow:
  semantic search on the fallback path only, measured on new cases; and a code rule that an uncertain match
  cannot change a reminder.
- **Wider evaluation.** The next runs should cover more models, 2,000 agents live, and real execution agents
  instead of stubs.

## How I'd verify and monitor it in production

- **Roll out behind a flag:** keep the old roster path available and compare the two on the same traffic.
- **Log each dispatch event:** attempted, submitted and completed. Then track three rates: creation when a
  matching agent already existed, rejected reuse, and `search_agents` calls per turn.
- **Alert on roster bytes per turn.** With the fix this should stay flat; growth means the cap broke.
- **Grow the fixtures from production misses.** Turn each confirmed misroute into a case in `cases.json`.

## What the evaluation taught me

The evaluator needed as much checking as the fix. Reading pilot traces by hand found three grading bugs, listed
in [SUBMISSION.md](SUBMISSION.md), and a cost estimate 3.25× too low. My first search-rescue set was also built
wrong: it hid the target among 100 identical reminders, so asking was the right answer. The main run took 7 hours
with no progress output, so the harness now writes each trial as it finishes and runs trials in parallel.
