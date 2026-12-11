# Design notes

## How I approached it

I didn't start with a solution. I first measured the problem on the unmodified code, then turned each claim into
a failing test (commit `ead1c49`). Only after that did I choose a fix. Before any code, the plan was reviewed by
several AI reviewers. I then checked each implementation commit myself: I read the diff and ran the tests on the
exact commit.

The measurement changed my view of the problem. I expected the main failure to be a long list confusing the
model. At up to 500 agents with Haiku it wasn't: upstream scored the same at 2 agents as at 500. The real
problem is that an agent's name is the only thing the model sees. Cost does grow without limit, but the wrong
choices come from missing evidence. So the fix has two jobs:

1. **Bound the cost:** always show a fixed number of agents.
2. **Show the right agent with the evidence needed to choose it.**

## Choices and alternatives

| Option | Why not, or why |
|---|---|
| Show the N most recent agents | It bounds cost, but recall falls to half: 22/44 offline and 43% live. The old agent that holds the work is exactly the one that falls out. Kept as a baseline. |
| Embedding search over descriptions | The upstream explainer suggests it. It needs a vector store and an embedding call on every turn, and a paraphrase still misses when the description is thin. The reminder evidence below was the stronger signal in this data. It is the next step for paraphrases (see below). |
| Cluster or archive dormant agents | Archiving hides the very agents that own long-running reminders, so a weekly reminder agent looks dormant. |
| **Rank with evidence, cap the list, add search** | Chosen. Reminders are the strongest evidence of ownership, so they rank first, followed by keyword overlap with name and purpose, then recent use. Search covers what the list misses, and a separate create tool stops accidental duplicates. |

Smaller decisions:

- **Names stay the key.** Moving to IDs would migrate logs and SQLite owners for no gain in this task. The
  directory adds a purpose and a last-use time next to each name, and collisions are detected at creation.
- **Reminder lookup is read-only and owner-labelled.** The prompt shows which agent owns a matching reminder.
  Only that agent can change it, and the runtime enforces this, not the prompt.
- **One rule for every roster size.** An early version special-cased small rosters to pass a size test, and I
  removed it. A small roster now costs about 200 B more than upstream, and that cost is reported.

## Known weaknesses and next steps

- **Look-alike new tasks.** Showing each agent's purpose makes an old agent with a similar topic more tempting
  for new work: 25 of the fix's 30 live misses are of this kind. Two next steps: tell the model that reuse
  requires continuing that agent's work, not just sharing its topic; and rank by similarity to the agent's
  recent work, not only its first instruction.
- **Ambiguity marked in code.** When two shown reminders both match, the code should mark them as ambiguous
  rather than rely on the model to notice.
- **Paraphrases with no shared words.** Offline, 4 of 44 cases miss for this reason, for example "landlord"
  versus "Ottawa lease". Embeddings over purpose and recent journal lines are the natural addition, measured
  with the same evaluator.
- **Wider evaluation.** The next runs should cover more models, 2,000 agents live, and real execution agents
  instead of stubs.

## How I'd verify and monitor it in production

- **Roll out behind a flag:** keep the old roster path available and compare the two on the same traffic.
- **Log each dispatch event:** attempted, submitted and completed. Then track three rates: creation when a
  matching agent already existed, rejected reuse, and `search_agents` calls per turn.
- **Alert on roster bytes per turn.** With the fix this should stay flat; growth means the cap broke.
- **Grow the fixtures from production misses.** Turn each confirmed misroute into a case in `cases.json`.

## What the evaluation taught me

The evaluator needed as much checking as the fix. After each pilot I read the traces by hand, and three grading
bugs came out, listed in SUBMISSION.md. Two of them favoured my own fix, and I fixed those too. The cost
estimator was 3.25× low at first, so I recalibrated it from recorded usage. The full run went 7 hours without
progress output. Next time I'd stream results to disk and run trials in parallel.
