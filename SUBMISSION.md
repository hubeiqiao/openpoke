# Execution agent overload in OpenPoke

The fix is on branch `codex/overload-v5`, built on upstream `5b5f635`. Read this file first. The reasoning is in
[DESIGN.md](DESIGN.md), and the evaluator is described in [evals/README.md](evals/README.md).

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
2. **A name alone says too little.** The model can't see which agent owns the sump-pump reminder, or that two
   agents each hold a dentist reminder. It then creates a duplicate agent, which can't see the reminder, or it
   changes the wrong reminder without asking.

The code paths are `server/agents/interaction_agent/agent.py:20-58`, which renders the roster, and
`runtime.py:65-118,144-184`, which sends it on both the user path and the callback path. In
`interaction_agent/tools.py:112-149`, an unknown name silently creates an agent. The tests in commit `ead1c49`
reproduce each of these on the unmodified code.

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
- **Owner enforcement.** An execution agent could change another agent's reminder by passing an extra
  `agent_name` argument; the runtime now rejects arguments outside the tool's schema (test T21). On the old
  code, this call paused the other agent's reminder in SQLite.
- **Honest accounting.** A dispatch is recorded as attempted, submitted and then completed, so a rejected
  dispatch no longer counts. Callbacks carry their senders as data, not as text.

Commit `2b06943` (with follow-up `effbcf2`) fixes one more problem found on the way, described below.

## How it was tested

**Unit and regression tests:** `pytest tests -q` gives 49 passed, with no network calls. Tests marked
`# UPSTREAM BUG` assert the old behaviour in commit 1, and later commits flip them.

**Offline evaluator, which uses no model.** It answers one question: is the agent the user means among the ones
shown? There are 44 hand-written cases in four types: required reuse, preferred reuse, new task and ambiguous.
Many are deliberately hard: requests that share no words with the agent, look-alike agents for the same person,
and agents that can be found only through their reminder. Results at 500 agents, K = 8
([offline-experiments-23a2f51.md](evals/results/offline-experiments-23a2f51.md)):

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

Was the first dispatch the right one, or was asking the right move:

| Agents | Upstream | Last 8 | Fix |
|---:|---:|---:|---:|
| 2 | 58/132 | 64/132 | 116/132 |
| 10 | 54/132 | 54/132 | 120/132 |
| 100 | 54/132 | 58/132 | 130/132 |
| 500 | 54/132 | 50/132 | 132/132 |
| **All** | **220/528 (42%)** | **226/528 (43%)** | **498/528 (94%)** |

By case type, fix against upstream:

| Case type | Upstream | Fix |
|---|---:|---:|
| Reminders | 51/132 | 132/132 |
| Ambiguous, where it should ask | 3/132 | 127/132 |
| Old email threads | 84/132 | 132/132 |
| New tasks | 82/132 | 107/132 |

### What the results do and don't show

- **At these sizes, upstream's failure is not list length.** Haiku scores about the same with 2 agents as with
  500. Upstream fails because names carry no evidence. The fix wins by showing the right evidence, and its
  bounded size is what keeps the cost flat as agents accumulate.
- **The fix still misses 30 of 528.** In 25, a new task was reused by an old agent with a similar topic. In
  5, one ambiguous pickup reminder was acted on without asking. Showing purposes makes look-alike agents more
  tempting; DESIGN.md covers the next steps.
- **Outcome scores are limited by the stubs.** For new tasks, the stub returns a one-line summary rather than a
  draft, and Haiku sensibly asks for the full text, which is graded as a failure. A rerun of the 13 affected
  cases with better stubs ([live-provider-cae7e88.md](evals/results/live-provider-cae7e88.md)) gave reminders
  8/8 for the fix against 4/8 for upstream. On new tasks the fix was only slightly ahead, 36/44 against 31/44
  over one run, which is not conclusive.
- **Only one model was tested, with fixtures I wrote myself.** These results are evidence for this design,
  not a benchmark.

### How the evaluator itself was checked

I read the traces by hand after each pilot and fixed three grading bugs before the full run. Two of them
favoured the fix:

1. The first-dispatch grader counted a correct choice followed by a retry as wrong (`f277dac`).
2. The stub executor changed a reminder only if every word of the request appeared in it. The fix shows the
   reminder text, so it could copy that text exactly and upstream could not. This favoured the fix
   (`6b8504f`).
3. Thread answers had to match an exact sentence, so correct answers worded differently failed. This also
   favoured whichever version happened to phrase things the expected way (`5c3b83f`).

Every saved pilot record is committed, including the ones graded with the biased rules.

### Cost

Live evaluation cost $13.80, computed from the returned token counts at OpenRouter's listed Haiku 5.5 price of
$0.10/M input and $0.50/M output. OpenRouter reported $0 per call because usage accounting was not requested.
The estimates were low: the first by 3.25×, and the full run's calibrated estimate of $8.25 came in at $11.23.

## A second problem, fixed

**A tool error is recorded as success** (`2b06943`, `effbcf2`). Trigger tools return errors as values, for
example `{"error": "Trigger 4 not found"}`, but `execution_agent/runtime.py` treated any value as success. The
interaction agent therefore received `[SUCCESS]`. Now an unresolved error reaches the callback as `[FAILED]`,
with the agent's own reply kept next to it. Only a successful retry of the same call clears it. Tests T17 and
T18 cover this.

## Other problems, flagged

- **Unrelated requests wait for each other.** One shared batch fires its callback only when every running agent
  has finished (`batch_manager.py:98-144`). In a reproduction with a fake executor, 40 fast tasks finished by
  0.15 s, but their results arrived only at 2.0 s, together with one slow task. Fix: one batch per user request.
- **The roster file is truncated before its lock is taken**, because it is opened with `w` first
  (`roster.py:43-50`).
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
