# Execution agent overload in OpenPoke

Upstream OpenPoke sends every execution agent ever created, by name only, on every user turn and callback. The
prompt grows without limit, and the model lacks the evidence to pick the right agent. This branch
(`codex/overload-v5`, on upstream `5b5f635`) shows at most 8 ranked agents in at most 2 KB, each with its purpose
and any matching reminder. It splits reuse, search and create into separate tools and enforces reminder ownership
in the runtime. Across 1,584 live trials on Haiku 5.5, the share of first dispatches to the right agent rose from
42% to 94%, and the roster stayed at about 1 KB at 500 agents.

The reasoning is in [DESIGN.md](DESIGN.md), and the evaluator is described in [evals/README.md](evals/README.md).

## The problem

Every message the interaction agent handles, from the user or from a finished execution agent, contains every
execution agent ever created. Each one appears only by name:

```
<active_agents>
<agent name="Email Alice" />
<agent name="Household queue" />
... one line per agent, forever ...
</active_agents>
```

This causes two failures:

1. **Cost grows without limit.** With realistic agent names the roster takes 116 B at 2 agents, 26 KB at 500 and
   106 KB at 2,000. It is sent on every turn and every callback
   ([offline-5b5f635.md](evals/results/offline-5b5f635.md)).
2. **A name alone says too little.** The model can't tell which agent owns a sump-pump reminder, or notice that
   two agents each hold a dentist reminder. It creates a duplicate agent, which can't reach the reminder, or it
   changes the wrong reminder without asking.

In `server/agents/interaction_agent/`, `agent.py:20-58` renders the roster, `runtime.py:65-118,144-184` sends it
on both user turns and callbacks, and `tools.py:112-149` silently creates an agent for an unknown name. Commit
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

- **A bounded, ranked roster.** The interaction agent sees at most 8 agents in at most 2 KB, on both the user
  path and the callback path. Agents are ranked first by a matching reminder, then by keyword overlap with each
  agent's name and purpose, then by recent use. Each row shows the agent's purpose and, when one matches, a
  reminder excerpt with its owner.
- **Three explicit tools.** `send_message_to_agent` only reuses an existing agent; an unknown name returns
  close matches instead of creating one. `search_agents` reaches every agent that isn't shown.
  `create_agent` is the only way to start new work.
- **Owner enforcement.** An execution agent could pause another agent's reminder in SQLite by passing an extra
  `agent_name` argument. The runtime now rejects any argument outside the tool's schema.
- **Dispatch accounting.** Each dispatch is recorded as attempted, submitted and then completed, so a rejected
  call no longer counts as work sent. Callbacks carry their senders as structured data instead of text that has
  to be parsed.

## How it was tested

**Unit and regression tests:** `pytest tests -q` gives 49 passed, with no network calls. Tests marked
`# UPSTREAM BUG` assert the old behaviour in commit 1, and later commits flip them.

**Offline evaluator, which uses no model.** It answers one question: is the agent the user means among the ones
shown? There are 44 hand-written cases in four types: reminders (required reuse), old email threads (preferred
reuse), new tasks, and ambiguous requests. Many are deliberately hard: requests that share no words with the
agent, look-alike agents for the same person, and agents that can be found only through their reminder. The 22
cases with a known target agent are each placed first and last among 500 agents, which gives 44 checks with an
8-agent cap ([offline-experiments-23a2f51.md](evals/results/offline-experiments-23a2f51.md)):

| Version | Right agent shown | Roster size |
|---|---:|---:|
| Upstream, all agents | 44/44 | about 26 KB |
| Last 8 created | 22/44 | about 0.4 KB |
| Fix | 40/44 | about 1 KB |
| Fix without reminder evidence | 33/44 | about 1 KB |

**Live evaluator.** This runs the real interaction loop on `anthropic/claude-haiku-5.5` through OpenRouter.
Execution agents are scripted stubs, the reminders are real SQLite and the mailbox is synthetic. The run
covered 44 cases × 3 versions × 4 roster sizes × 3 runs, 1,584 trials in all
([live-provider-5c3b83f.md](evals/results/live-provider-5c3b83f.md)).

First dispatch correct, or asked when the request was ambiguous:

| Agents | Upstream | Last 8 | Fix |
|---:|---:|---:|---:|
| 2 | 58/132 | 64/132 | 116/132 |
| 10 | 54/132 | 54/132 | 120/132 |
| 100 | 54/132 | 58/132 | 130/132 |
| 500 | 54/132 | 50/132 | 132/132 |
| **All** | **220/528 (42%)** | **226/528 (43%)** | **498/528 (94%)** |

By case type:

| Case type | Upstream | Fix |
|---|---:|---:|
| Reminders (required reuse) | 51/132 | 132/132 |
| Ambiguous (should ask) | 3/132 | 127/132 |
| Old email threads (preferred reuse) | 84/132 | 132/132 |
| New tasks | 82/132 | 107/132 |

### What the results do and don't show

- **At these sizes, upstream's failure is not list length.** Haiku scores about the same with 2 agents as with
  500. Upstream fails because names carry no evidence. The fix wins by showing the right evidence, and its
  bounded size is what keeps the cost flat as agents accumulate.
- **The fix still misses 30 of 528.** In 25, the model reused an existing agent with a similar topic instead of
  creating a new one. In 5, it acted on an ambiguous pickup reminder without asking. Showing purposes makes
  look-alike agents more tempting; [DESIGN.md](DESIGN.md) covers the next steps.
- **Task-completion scores are limited by the stubs.** Beyond picking the agent, each trial also grades whether
  the task was done (166/528 upstream, 174/528 last 8, 380/528 fix). Two stub flaws depressed these scores. A
  stub agent that owned one reminder ignored requests sharing no words with it, and the new-task stub returned a
  one-line summary, so Haiku sensibly asked for the full draft. I fixed the first and reran the 13 affected
  cases once at each of the 4 roster sizes ([live-provider-cae7e88.md](evals/results/live-provider-cae7e88.md)).
  The right agent was chosen in 8/8 reminder trials for the fix against 4/8 for upstream, and in 36/44
  new-task trials against 31/44, which is too close over one run to be conclusive.
- **Only one model was tested, with fixtures I wrote myself.** These results are evidence for this design,
  not a benchmark.

### How the evaluator itself was checked

I read the traces by hand after each pilot and fixed three grading bugs before the full run. One of them
favoured my own fix:

1. The first-dispatch grader counted a correct choice followed by a retry as wrong (`f277dac`).
2. The stub executor changed a reminder only if every word of the request appeared in it. The fix shows the
   reminder text, so its model could copy that text exactly and upstream's could not. This favoured the fix
   (`6b8504f`).
3. Thread answers had to match an exact sentence, so correct answers worded differently failed (`5c3b83f`).

Every saved pilot record is committed, including the ones graded with the biased rules.

### Cost

All live runs together cost $13.80: three pilots, the full run ($11.23) and the 13-case rerun. Costs are
computed from returned token counts at OpenRouter's listed Haiku 5.5 price of $0.10/M input and $0.50/M output.
OpenRouter reported $0 per call because usage accounting was not requested. The estimates were low: the first
pilot's by 3.25×, and the full run's calibrated estimate of $8.25 against $11.23 actual.

## A second bug fixed: tool errors reported as success

Trigger tools return errors as values, for example `{"error": "Trigger 4 not found"}`, but
`server/agents/execution_agent/runtime.py` treated any return value as success, so the interaction agent
received `[SUCCESS]` (`2b06943`, `effbcf2`). An unresolved error now reaches the callback as `[FAILED]`, with the
agent's own reply next to it. Only a successful retry of the same call clears the error. Regression tests cover
both the journal and the callback.

Roster writes were also fixed along the way in `8d87877` with a [lock file](server/services/execution/roster.py#L55) and [atomic replacement](server/services/execution/roster.py#L90).

## Other problems, flagged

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
python -m pytest tests -q
python -m evals.run offline --experiments
python -m evals.run live --model anthropic/claude-haiku-5.5 --cases pilot --sizes 10,500 --dry-run
```

A live run without `--dry-run` needs `OPENROUTER_API_KEY` and prints a cost estimate before it starts.
