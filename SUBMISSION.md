# Execution agent overload in OpenPoke

OpenPoke keeps a helper agent for every job. On every message, the interaction agent sees all of them, by name
only. After months of use that is hundreds of names, and no way to tell which helper holds which reminder.
So it guesses. Given "Pause my dentist reminder" with two dentist reminders, the original paused one without
asking in all 12 trials; the fix asked in all 12. Across the 11 ambiguous cases, early changes fell from 52 to 5
of 132. Given a reminder owned by a helper with an unrelated name, it starts a new
helper that can't see the reminder.

This branch shows at most 8 ranked helpers in at most 2 KB, each with its purpose and any matching reminder. It
splits reuse, search and create into separate tools and enforces reminder ownership in code. Across 1,584 live
trials on Haiku 5.5 ([live-provider-5c3b83f.md](evals/results/live-provider-5c3b83f.md)):

| | Original | Newest 8 | Fix |
|---|---:|---:|---:|
| Ambiguous request: a reminder changed before the user clarified | 52/132 | 48/132 | **5/132** |
| Ambiguous request: two or more reminders changed | 28/132 | 19/132 | **0/132** |
| Correct routing decisions (reuse, create, or ask) | 220/528 (42%) | 226/528 (43%) | **498/528 (94%)** |
| Interaction input tokens per request, 500 agents | 157,300 | 44,907 | **42,074** |

The first two rows come from the reminder database before and after each trial, not from grading the model's
choice. The fix was rerun on the final code after three later bug fixes: 497/528 correct decisions, and 3/132
reminders changed before clarification ([live-provider-2909092-fix44.md](evals/results/live-provider-2909092-fix44.md)).

The reasoning is in [DESIGN.md](DESIGN.md), and the evaluator is described in [evals/README.md](evals/README.md).
The branch is `codex/overload-v5`, built on upstream `5b5f635`.

## The problem

Every message the interaction agent handles, from the user or from a finished execution agent, contains every
execution agent ever created:

```
<active_agents>
<agent name="Email Alice" />
<agent name="Household queue" />
... one line per agent, forever ...
</active_agents>
```

1. **A name alone says too little.** The model can't tell which agent owns a reminder, or notice that two agents
   each hold a matching one. Even with 2 agents, the original chose the right agent for an old reminder in only
   20 of 33 trials.
2. **It gets worse as agents accumulate.** The same score falls to 11 of 33 at 10 agents, 9 at 100 and 11 at 500.
   The fix scores 33 of 33 at every size. Overall routing scores look flat (58/132 at 2 agents, 54/132 at 500)
   because the original already fails without evidence at 2 agents, which hides this drop.
3. **Cost grows without limit.** With realistic names the roster takes 116 B at 2 agents, 26 KB at 500 and 106 KB
   at 2,000, on every turn and every callback ([offline-5b5f635.md](evals/results/offline-5b5f635.md)).

In `server/agents/interaction_agent/`, `agent.py:20-58` renders the roster, `runtime.py:65-118,144-184` sends it
on user turns and callbacks, and `tools.py:112-149` silently creates an agent for an unknown name. Commit
`ead1c49` reproduces each failure on the unmodified code.

## The fix

```mermaid
flowchart LR
  M[User message or callback] --> S[select_agents]
  R[(Reminders, read-only)] --> S
  D[(Agent directory: name, purpose, last use)] --> S
  S -->|at most 8 agents, at most 2 KB| P[Interaction agent prompt]
  P -->|known agent| U[send_message_to_agent: reuse only]
  P -->|not shown| Q[search_agents: 5 results, 1 KB, paged]
  P -->|new work| C[create_agent: name, purpose, instructions]
```

- **A bounded, ranked roster.** At most 8 agents in at most 2 KB, on both the user path and the callback path.
  Agents are ranked first by a matching reminder, then by keyword overlap with each agent's name and purpose, then
  by recent use. Each row shows the agent's purpose and, when reminders match, short excerpts and how many match,
  so the model can see when one agent owns two candidates.
- **Three explicit tools.** `send_message_to_agent` only reuses an existing agent; an unknown name returns close
  matches instead of creating one. `search_agents` pages through every matching agent. `create_agent` is the
  only way to start new work.
- **Owner enforcement.** An execution agent could pause another agent's reminder in SQLite by passing an extra
  `agent_name` argument. The runtime now rejects any argument outside the tool's schema.
- **Dispatch accounting.** Each dispatch is recorded as attempted, submitted and then completed, so a rejected
  call no longer counts as work sent. Callbacks carry their senders as structured data.
- **Untrusted text stays data.** Reminder excerpts and purposes are user-derived. They are truncated, stripped of
  characters invalid in XML and attribute-escaped (`server/agents/agent_ranking.py`), and ownership is checked in
  code, so text in a reminder cannot grant access to another agent's reminders.

The trade-off: with 2 agents the first request is 8% larger than upstream's (4,671 against 5,033 input tokens),
because purposes and the new tools are described.

## How it was tested

**Unit and regression tests:** `pytest tests -q` gives 65 passed, with no network calls. Tests marked
`# UPSTREAM BUG` assert the old behaviour in commit 1, and later commits flip them.

**Offline evaluator, which uses no model.** It answers one question: is the agent the user means among the ones
shown? There are 44 hand-written cases in four types: reminders (required reuse), old email threads (preferred
reuse), new tasks, and ambiguous requests. Many are deliberately hard: requests that share no words with the
agent, look-alike agents for the same person, and agents found only through their reminder. The 22 cases with a
known target agent are each placed first and last among 500 agents, which gives 44 checks with an 8-agent cap
([offline-experiments-23a2f51.md](evals/results/offline-experiments-23a2f51.md)):

| Version | Right agent shown | Roster size |
|---|---:|---:|
| Upstream, all agents | 44/44 | about 26 KB |
| Newest 8 | 22/44 | about 0.4 KB |
| Fix | 40/44 | about 1 KB |
| Fix without reminder evidence | 33/44 | about 1 KB |

The 4 misses are paraphrases that share no words with the agent, such as "landlord" for an agent about a lease.

**Live evaluator.** This runs the real interaction loop on `anthropic/claude-haiku-5.5` through OpenRouter.
Execution agents are scripted stubs, the reminders are real SQLite and the mailbox is synthetic. The main run
covered 44 cases × 3 versions × 4 roster sizes × 3 runs, 1,584 trials. A routing decision is correct when the
first dispatch reuses the right agent, creates a new one for new work, or asks first when the request is ambiguous.

| Agents | Original | Newest 8 | Fix |
|---:|---:|---:|---:|
| 2 | 58/132 | 64/132 | 116/132 |
| 10 | 54/132 | 54/132 | 120/132 |
| 100 | 54/132 | 58/132 | 130/132 |
| 500 | 54/132 | 50/132 | 132/132 |

| Case type | Original | Fix |
|---|---:|---:|
| Reminders (required reuse) | 51/132 | 132/132 |
| Ambiguous (should ask) | 3/132 | 127/132 |
| Old email threads (preferred reuse) | 84/132 | 132/132 |
| New tasks | 82/132 | 107/132 |

**Search rescue.** A separate set checks what happens when the right agent is not among the 8 shown.
Eight cases put the right agent outside the 8 shown at 100 and 500 agents because the user words it differently, for example "heater gauge" for an agent
holding a boiler-pressure reminder. Each case has a rewording that the real `search_agents` finds on its first
page. 144 trials ([live-provider-7310475-search_rescue-76ff2fd711e6.md](evals/results/live-provider-7310475-search_rescue-76ff2fd711e6.md)):

Upstream shows every agent, so to create the same condition its control has the target row removed from the
rendered list (`evals/search_rescue.py`). This is a stress test, not unmodified upstream; the main 1,584-trial run
used no such change.

| | Upstream, target withheld | Newest 8 | Fix |
|---|---:|---:|---:|
| Searched | n/a | n/a | 31/48 |
| Found the hidden agent | n/a | n/a | 7/42 |
| The four direct reminder cases: an unrelated reminder changed | 15/24 | 0/24 | 1/24 |

Search does not rescue paraphrases. In the four direct reminder cases (kiln, boiler, sump pump, gum specialist)
the fix searched in all 24 trials and found the right agent in none: the model searches with the user's own
words, and keyword search cannot connect "heater gauge" to "boiler pressure". In 23 of the 24 it named the closest
reminders and asked without changing anything. In one it paused an unrelated reminder, Dr. Shah's routine
cleaning, and then asked whether to undo it. Six of the 7 finds are the two-dentist case, where it asked which
dentist. So the next step has two parts: better retrieval for paraphrases, and a rule in code that an uncertain
match cannot change a reminder.

### What the results do and don't show

- **The fix still misses 30 of 528.** In 25, the model reused an existing agent with a similar topic instead of
  creating a new one. All 25 happened at 2 or 10 agents (16 and 9), where the look-alike is always among the 8
  shown; at 100 and 500 agents there were none. In 5, it acted on
  an ambiguous pickup reminder without asking. [DESIGN.md](DESIGN.md) covers the next steps.
- **Routing is not task completion.** Each trial also grades whether the task was done: 166/528 for the original,
  174/528 for newest 8 and 380/528 for the fix in the main run. Two stub flaws depressed these scores for every
  version and were fixed afterwards. On the final code the fix passes 471/528 scripted outcome checks. These
  checks do not prove the user got what they asked for: for 9 of the 11 new-task cases the check only confirms
  that a stub reported success, and 69 of the fix's 81 new-task passes rest on that alone. In one passing trial
  the user's last message was "I'm still waiting on the full text of the piano tuner draft." The original and
  newest 8 were not rerun with the corrected stubs, so outcomes are not compared across versions.
- **The live run predates three bug fixes** from an outside review: search stopped at 32 results, an agent with
  two matching reminders showed only one, and a corrected retry was still reported as failed. Each was fixed
  test-first, and the fix was then rerun on the final code with the same routing result (497/528).
- **One model, cases I wrote, scripted helpers.** These results are evidence for this design, not a benchmark.

### How the evaluator itself was checked

I read the traces by hand after each pilot and fixed three grading bugs before the main run. One of them
favoured my own fix:

1. The first-dispatch grader counted a correct choice followed by a retry as wrong (`f277dac`).
2. The stub executor changed a reminder only if every word of the request appeared in it. The fix shows the
   reminder text, so its model could copy that text exactly and upstream's could not. This favoured the fix
   (`6b8504f`).
3. Thread answers had to match an exact sentence, so correct answers worded differently failed (`5c3b83f`).

The first search-rescue set was also built wrong: it hid the target among about 100 agents holding identical
reminder text, so asking the user was the correct response. Its run is kept as
[live-provider-2909092-rescue-v1.md](evals/results/live-provider-2909092-rescue-v1.md), and the set was rebuilt.
Every saved run is committed, including those graded with biased rules.

### Cost

All live runs together cost $18.87, computed from returned token counts at OpenRouter's listed Haiku 5.5 price
of $0.10/M input and $0.50/M output. OpenRouter reported $0 per call because usage accounting was not requested.
Estimates were low every time: the first pilot's by 3.25×, the main run's calibrated $8.25 against $11.23 actual,
and the search-rescue run's $0.52 against $1.60.

## A second bug fixed: tool errors reported as success

Trigger tools return errors as values, for example `{"error": "Trigger 4 not found"}`, but
`server/agents/execution_agent/runtime.py` treated any return value as success, so the interaction agent
received `[SUCCESS]` (`2b06943`, `effbcf2`, `7aa63e4`). An unresolved error now reaches the callback as
`[FAILED]`, with the agent's own reply next to it. A successful retry of the same call clears the error,
including a retry that drops an argument the runtime rejected. Regression tests cover the journal and the callback.

Roster writes were also fixed along the way in `8d87877` with a [lock file](server/services/execution/roster.py#L55)
and [atomic replacement](server/services/execution/roster.py#L90).

I fixed these two because they sit on the path being evaluated: a false `[SUCCESS]` corrupts the callback the
interaction agent routes on. The problems below are outside that path, so they are reproduced or located, not fixed.

## Other problems, flagged

- **One request can keep generating work.** The interaction loop stops after 8 model calls, but each callback
  starts a fresh runtime with a fresh 8 (`batch_manager.py:189-201`). In the fix rerun, 114 of 132 new-task
  trials dispatched more than once and 70 three or more, up to 9, partly because stubs return short results.
  Fix: a budget per user request, and stop re-dispatching when a callback brings nothing new.
- **Deep search pages compete with the same 8 calls.** Search returns 5 agents per page, so a target on the
  seventh page leaves no calls to dispatch and reply. Fix: reserve calls for dispatch and the reply, and ask the
  model for a narrower query instead of paging further.
- **The evaluator can reuse a stale result.** Resumed runs are keyed by commit, case id, model, version, size and
  run, not by case content, so editing an uncommitted case and rerunning reuses the old result
  (`evals/trials.py`). The committed runs used committed cases and code, so they are not affected. Fix: add the
  case content and prompts to the key.

- **Unrelated requests wait for each other.** One shared batch fires its callback only when every running agent
  has finished (`batch_manager.py:98-144`). In a reproduction with a fake executor, 40 fast tasks finished by
  0.15 s, but their results arrived only at 2.0 s, together with one slow task. Fix: one batch per user request.
- **Repeated `wait` calls can exhaust** the 8-step interaction loop (`interaction_agent/runtime.py:144-186`).
- **The scheduler loop stops on one exception** while the health check still reports ok
  (`trigger_scheduler.py:58-66`, `routes/meta.py:19`).
- **A paused reminder that was already selected can still fire** (`trigger_scheduler.py:68-101`).
- **Email sends rely on prompt wording** for user confirmation (`tools/gmail.py:376-427`).
- **All five model roles default to `anthropic/claude-sonnet-4`**, which is retired (`config.py:53-58`).

## Run it

```bash
git clone https://github.com/hubeiqiao/openpoke.git
cd openpoke
python3.12 -m venv .venv && source .venv/bin/activate
python -m pip install -r server/requirements.txt pytest
python -m pytest tests -q
python -m evals.run offline --experiments
python -m evals.run live --model anthropic/claude-haiku-5.5 --cases pilot --sizes 10,500 --dry-run
```

Python 3.11 or newer is required. A live run without `--dry-run` needs `OPENROUTER_API_KEY` plus
`--input-price-per-million` and `--output-price-per-million`, and prints a cost estimate before it starts.
