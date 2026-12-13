# Walkthrough

A 4-minute AI-narrated summary of [SUBMISSION.md](SUBMISSION.md).

- Video: https://youtu.be/BPWabC7cXiU
- Slides: https://hubeiqiao.com/general-magic/openpoke

## Chapters

| Time | Chapter |
|---|---|
| 0:00 | Summary |
| 0:28 | The problem |
| 0:52 | Directing AI |
| 1:42 | The fix |
| 2:52 | Results & failures |
| 3:36 | Next steps |

## Transcript

**0:00 · OpenPoke take-home: the short version**
Parsa, here's my walkthrough of General Magic's take-home: find and fix agent overload in OpenPoke. OpenPoke is an open-source assistant that hands work to helper agents, each with its own history. Across 132 trials of unclear requests per version, the original changed a reminder too early in 52. My fix did it in 5. I wouldn't enable live changes. It paused the wrong reminder in all six aquarium runs.

**0:28 · Pause my dentist reminder**
Imagine you have two dentist reminders. You ask your assistant to pause one. It says, "Done." But you never told it which one. Kim or Lee? In all 12 test runs, the original acted before asking. The fix asked first in all 12. The original happened to guess Kim. A test that checked only the final state would have passed both.

**0:51 · I started with the user**
I didn't understand agent overload. My first question was about the user. If I sent that text, what would I see on my phone?

**1:00 · Where did the example come from?**
While I was still trying to understand the problem, the AI drafted a fix. It invented the "Stop it" example and filled in numbers. I rejected the draft and asked for evidence I could check.

**1:11 · Earlier that evening, I hit pause**
I had let us move ahead before I understood the problem. So I asked for alternatives, a plan checked against the code, and fresh reviews. Who does this hurt? Why does it happen? How can we verify the fix?

**1:27 · Without AI, I have no idea how to do this**
Without AI, I have no idea how to do this. But with AI, I can do it. AI agents wrote the code, tests and evaluators. I directed the work, challenged the results and decided what to keep.

**1:41 · Could it find the right helper?**
Every request lists every helper. An unknown name silently creates another, making the next list longer. With 500 helpers, the original sent the request to the right helper on its first try in only 11 of 33 trials. My fix got all 33.

**1:59 · The shortcut created more helpers**
We tried the newest eight. Every request in this test needed a helper that already existed. The shortcut created a new one in 85 of 132 trials. The original did that in 46 trials. With my fix, it never happened in this test. Cutting the list that way could hide the very history I wanted to keep.

**2:22 · This time, it asks which dentist**
We rank helpers by matching reminders first, then by name, purpose and recent use. We show up to eight helpers. If those aren't enough, the assistant can search. Creating a helper takes a separate decision. Here, the cleaning with Dr. Kim is under dentist appointments. The follow-up with Dr. Lee is on the family calendar. Both could be right, so the assistant asks, and this time you get to choose. You say, "Dr. Kim, please." In the test database, Kim's reminder is paused. Lee's stays active.

**2:52 · How did the fix perform?**
Across all the scenarios, correct routing went from about 42% to 94%. The routing model was live, and the helpers were simulated. We still need to test whether real helpers finish the job.

**3:06 · Which reminder did it pause?**
I asked it to pause the reminder to rinse the fish tank screening pad. I meant the sponge in the aquarium filter. There's another reminder to rinse algae off the glass. The glass reminder got paused; the filter reminder was still active. That happened in all six runs of this test, even with the fix. In five of those six runs, it never searched the other helpers. The check knew the helper owned that reminder. It didn't know I meant a different one.

**3:36 · I'd start with an isolated copy**
With the customer's permission, I'd test on a protected, isolated copy of their data. No live changes. I'd bind each confirmation to the specific reminder and the requested action.

**3:47 · AI helped me build it. I own the decisions.**
Thank you, Parsa. How does your team decide an agent is safe enough to act for a customer?

## Where the numbers come from

All trials are synthetic: a live routing model (Haiku 5.5) with scripted helpers.

| Claim | Evidence |
|---|---|
| Unclear requests, a reminder changed before clarification: 52/132 original, 5/132 fix | [Three-way report](evals/results/live-provider-5c3b83f.md); per-trial records in [live-provider-5c3b83f.json](evals/results/live-provider-5c3b83f.json). Compare each reminder's status before and after the first turn of the 11 ambiguous cases. |
| Dentist case: original acted without asking in 12/12, fix asked first in 12/12 | `ambiguous_dentist_reminder` in [cases.json](evals/fixtures/cases.json) and its rows in [live-provider-5c3b83f.md](evals/results/live-provider-5c3b83f.md) |
| Correct first routing at 500 helpers: 11/33 original, 33/33 fix | Size-500 required-reuse rows of [live-provider-5c3b83f.json](evals/results/live-provider-5c3b83f.json) |
| New helper created when reuse was required: 46/132 original, 85/132 newest eight, 0/132 fix | [dispatch-overhead-ccd1b8e.md](evals/results/dispatch-overhead-ccd1b8e.md) |
| Correct routing: 220/528 (41.7%) original, 498/528 (94.3%) fix | [SUBMISSION.md](SUBMISSION.md) and [live-provider-5c3b83f.md](evals/results/live-provider-5c3b83f.md) |
| Aquarium: wrong reminder paused in 6/6 retained-fix runs, no search in 5 of them | `heldout_aquarium_filter` in [search_rescue_heldout.json](evals/fixtures/search_rescue_heldout.json) and its fix rows in [live-provider-ccd1b8e-stage1-rescue.jsonl](evals/results/live-provider-ccd1b8e-stage1-rescue.jsonl); summary in [reformulation-decision-ccd1b8e.md](evals/results/reformulation-decision-ccd1b8e.md#what-the-held-out-traces-show) |
