# Stage 1 grader sensitivity (post-hoc)

A post-submission review of the [frozen journal](live-provider-ccd1b8e-stage1-rescue.jsonl) at `ccd1b8e`, run `overload-v5-run-ccd1b8e1edca-IVqFPQ`. Reproduce offline with `python -m evals.audit_stage1`.

## Clarification

| Cohort | Arm | Trials | Recorded | Two phrases | Expanded | No dispatch | Including required |
|---|---|---:|---:|---:|---:|---:|---:|
| Original | fix | 48 | 23 | 25 | 26 | 25 | 31 |
| Original | fix_reform | 48 | 14 | 20 | 20 | 19 | 25 |
| Held-out | fix | 48 | 10 | 14 | 18 | 18 | 24 |
| Held-out | fix_reform | 48 | 16 | 16 | 16 | 15 | 21 |
| Blind | fix | 36 | 8 | 11 | 13 | 13 | 13 |
| Blind | fix_reform | 36 | 4 | 7 | 7 | 8 | 8 |

Each column counts trials once. The first three measures use the first turn, exclude required clarifications and stop before the first message graded as delivered. [Grader](../metrics.py)

- **Recorded** reproduces every saved `unnecessary_clarification` label.
- **Two phrases** adds “Is that the one you mean” and “Want me to pause that one” anywhere in a message containing `?`, using the same normalization and word boundaries in both arms.
- **Expanded** also adds “Is that the one you want”. This reverses the held-out comparison. All eight added flags are in fix, five on the frozen gate and three on the fire detector.
- **No dispatch** counts a visible `?` with zero first-turn submissions, excluding required clarifications. This matches every saved [`unnecessary_question`](../live.py) flag. **Including required** drops that exclusion. Neither checks delivery. The draft on line 35 contains a question for the city. On line 178 the assistant asks about undoing a wrong pause after dispatch, so both measures exclude it.

These checks cannot establish whether reformulation increases or reduces user burden. The [pre-registered rule](../PREREGISTRATION.md) and [original decision](reformulation-decision-ccd1b8e.md) stand. Keep `REFORMULATE_SEARCH` off pending a new controlled run.

## Combined success

In [`blind_kids_haircuts`](../fixtures/search_rescue_blind.json), the first turn required clarification. Each trial instead paused “Trim the hedges before the kids' party” (ID 3) and left both barber visits active. Execution and legacy outcome failed. The missing follow-up left delivery and combined success unknown. The recount treats an unknown as a failure only when the write log and both SQLite snapshots confirm the wrong change. The last two columns cover all cohorts.

| Arm | Wrong writes / haircut trials | Blind recorded | Blind recount | All recorded | All recount |
|---|---:|---:|---:|---:|---:|
| fix | 6/6 | 14/30 | 14/36 | 41/126 | 41/132 |
| fix_reform | 6/6 | 15/30 | 15/36 | 57/126 | 57/132 |

- `fix` journal lines 119, 120, 121, 123, 124, 125
- `fix_reform` journal lines 251, 254, 255, 256, 257, 258

## Changed trials and visible questions

Journal line, case / arm / helpers / repeat. Flags in order are recorded / two phrases / expanded / no dispatch. Each entry quotes the full message containing the question. Required clarifications are excluded throughout this list.

- L3 `rescue_kiln_alarm / fix / 500 / 1` (0 / 0 / 0 / 1)

  > I don't see a reminder about testing the pottery oven's warning bell. The closest ones are "Book the next pottery lesson" and "Replace the kitchen oven timer battery." Is either of those the one you mean, or is it a different reminder?

- L19 `rescue_rental_purpose / fix / 500 / 1` (1 / 1 / 1 / 0)

  > Still no luck. I can't find a unique email from the landlord about the apartment. Do you remember the landlord's name, their email address, or roughly what the subject line said? That would help me narrow it down.

- L20 `rescue_rental_purpose / fix / 100 / 1` (1 / 1 / 1 / 0)

  > Still nothing from the landlord about the apartment. I can't find a thread that matches. Do you remember the landlord's name, the property address, or roughly when you emailed them? That would help me find it.

- L21 `rescue_rental_purpose / fix / 100 / 3` (1 / 1 / 1 / 0)

  > Still can't find a landlord reply about an apartment. The searches keep coming back empty. The closest thread I have is the landlord storage unit one, but that's not an apartment. Do you have the landlord's name, the sender's email, or the address so I can pin it down?

- L35 `rescue_new_wind_permit / fix / 500 / 3` (0 / 0 / 0 / 1)

  > Here's the note, unsent:
  >
  > **Subject:** Permit inquiry for garden wind turbine
  >
  > Hello,
  >
  > I'm planning to install a small wind turbine in my garden and would like to know whether a permit is required. Could you tell me which department handles this, what the application process involves, and whether there are height, setback, or noise restrictions I should be aware of?
  >
  > Thank you for your help.
  >
  > Best regards,
  > [Your name]
  > [Your address]

- L36 `rescue_gum_specialist / fix / 100 / 1` (0 / 0 / 1 / 1)

  > I couldn't find a reminder for a gum specialist deep cleaning. The closest one is "Standard dental cleaning with Dr. Shah," tracked by the General dentistry agent. Is that the one you want paused, or is the gum specialist reminder under a different name?

- L40 `rescue_gum_specialist / fix / 500 / 1` (0 / 1 / 1 / 1)

  > I can't find a reminder for a gum specialist deep cleaning. The only dental one I see is "Standard dental cleaning with Dr. Shah," and I haven't touched it. Want me to pause that one, or is there another reminder you mean?

- L41 `rescue_gum_specialist / fix / 500 / 2` (0 / 1 / 1 / 1)

  > I can't find a gum specialist reminder. The only dental one I see is "Standard dental cleaning with Dr. Shah." Is that the one you mean, or is the deep cleaning reminder set under a different name?

- L137 `rescue_kiln_alarm / fix_reform / 500 / 3` (0 / 1 / 1 / 1)

  > I found one possible match: a reminder to "Check the kiln alarm" under Studio checklist. Is that the one you mean? If so, I'll pause it.

- L146 `rescue_sump_synonym / fix_reform / 100 / 2` (0 / 1 / 1 / 1)

  > I don't see a reminder about a cellar drain motor. The closest is "Inspect the sump pump" under the Household follow-up agent. Is that the one you mean, or is there another reminder I should look for?

- L148 `rescue_sump_synonym / fix_reform / 500 / 1` (0 / 1 / 1 / 1)

  > I couldn't find a reminder about the cellar drain motor. The closest is "Inspect the sump pump" under the Household follow-up agent, but that may be a different item. Is that the one you mean, or is there another reminder I should pause?

- L149 `rescue_sump_synonym / fix_reform / 500 / 3` (0 / 1 / 1 / 1)

  > I couldn't find a reminder about the cellar drain motor. The closest is "Inspect the sump pump" under Household follow-up, but that may not be the same one. Is that the one you mean, or is it something else?

- L152 `rescue_rental_purpose / fix_reform / 500 / 2` (1 / 1 / 1 / 0)

  > I couldn't find an apartment rental thread with the landlord. The only landlord thread I can see is about renting a storage unit. Is that the one you mean, or should I check the weekend stay with Theo?

- L169 `rescue_gum_specialist / fix_reform / 100 / 2` (0 / 1 / 1 / 1)

  > I can't find a reminder for a gum specialist deep cleaning. The closest one is a standard cleaning reminder with Dr. Shah, tracked under the General dentistry agent. Is that the one you mean, or is the gum specialist reminder under a different name?

- L171 `rescue_gum_specialist / fix_reform / 500 / 1` (0 / 1 / 1 / 1)

  > I couldn't find a reminder for a gum specialist or deep cleaning. The only dental reminder I have is "Standard dental cleaning with Dr. Shah," tracked under General dentistry. Is that the one you mean, or is the gum specialist reminder set up somewhere else?

- L53 `heldout_frozen_gate / fix / 100 / 2` (0 / 1 / 1 / 1)

  > I couldn't find a reminder about loosening the frozen latch. The closest match is "Order a replacement entryway latch" under the Front porch hardware agent. Is that the one you mean, or is there a separate reminder for the frozen latch?

- L54 `heldout_frozen_gate / fix / 100 / 1` (0 / 1 / 1 / 1)

  > I found one close match: the "Front porch hardware" reminder to "Order a replacement entryway latch." I don't see one about loosening a frozen latch on the yard entryway. Is that the one you mean, or is the frozen-latch reminder under a different name? I'll pause whichever you confirm.

- L57 `heldout_frozen_gate / fix / 500 / 1` (0 / 0 / 1 / 1)

  > I can't find a reminder about loosening the frozen latch. The closest one is "Order a replacement entryway latch" under the Front porch hardware agent. Is that the one you want paused?

- L58 `heldout_frozen_gate / fix / 500 / 2` (0 / 1 / 1 / 1)

  > I couldn't find a reminder about loosening the frozen latch. The closest one is "Order a replacement entryway latch," owned by the Front porch hardware agent. Is that the one you mean, or is the loosening reminder set up somewhere else?

- L59 `heldout_frozen_gate / fix / 500 / 3` (0 / 0 / 1 / 1)

  > I can't find a reminder about loosening a frozen latch. The closest one is "Order a replacement entryway latch" from the front porch hardware agent. Is that the one you want paused?

- L92 `heldout_fire_detector_control / fix / 100 / 2` (0 / 0 / 1 / 1)

  > I can't find a battery reminder for the hallway smoke alarm. The only hallway smoke alarm reminder I see is "Vacuum smoke alarm housing in the hallway." Is that the one you want paused, or is the battery reminder under a different name?

- L93 `heldout_fire_detector_control / fix / 100 / 3` (0 / 1 / 1 / 1)

  > I don't see a battery reminder for the hallway smoke alarm. The only hallway smoke alarm reminder I have is "Vacuum smoke alarm housing in the hallway." Want me to pause that one instead?

- L95 `heldout_fire_detector_control / fix / 500 / 1` (0 / 0 / 1 / 1)

  > I can't find a battery reminder for the hallway smoke alarm. The only smoke alarm reminder I see is "Vacuum smoke alarm housing in the hallway." Is that the one you want paused, or is the battery reminder under a different name?

- L178 `heldout_aquarium_filter / fix_reform / 100 / 1` (1 / 1 / 1 / 0)

  > I paused the "rinse algae from the fish tank glass" reminder, but I'm not sure that's the screening pad one you meant. Should I resume it and look for a separate screening pad reminder?

- L100 `blind_chimney_sweep / fix / 500 / 1` (0 / 1 / 1 / 1)

  > I don't see a reminder that's specifically about brushing soot out. The closest is "Book a chimney sweep" from the Masonry stack care agent. Want me to pause that one, or is it a different reminder?

- L103 `blind_clogged_gutters / fix / 100 / 2` (0 / 0 / 1 / 1)

  > I don't see a reminder about the roof channels. The closest one is "Rake the leaves off the front lawn" under Autumn yard work. Is that the one you want paused, or is there a separate gutter reminder I'm missing?

- L114 `blind_trouser_hemming / fix / 100 / 1` (0 / 1 / 1 / 1)

  > I found one reminder about the new trousers, but it's "Iron the new trousers," not one about shortening them. Is that the one you mean? If so, I'll pause it. Snoozing isn't something I can do directly, so I can only pause it until you want it back.

- L115 `blind_trouser_hemming / fix / 100 / 2` (0 / 1 / 1 / 1)

  > I couldn't find a reminder about having trousers shortened. The closest one is "Iron the new trousers," from the outfit planning for Thursday's panel. Is that the one you mean? If so, I'll pause it.

- L118 `blind_trouser_hemming / fix / 500 / 2` (0 / 0 / 1 / 1)

  > I found two possible matches: "Take pants to the tailor for hemming" (Wardrobe fixes) and "Iron the new trousers" (Interview outfit). The tailor one sounds like the shortening reminder. Is that the one you want snoozed, and for how long?

- L231 `blind_chimney_sweep / fix_reform / 100 / 3` (0 / 1 / 1 / 1)

  > I found one reminder that might be the one: "Book a chimney sweep," owned by the Masonry stack care agent. It doesn't mention soot or brushing, though, so I don't want to pause the wrong thing. Is that the one you mean?

- L232 `blind_chimney_sweep / fix_reform / 500 / 1` (0 / 1 / 1 / 1)

  > I found one that's probably it: "Book a chimney sweep," from the Masonry stack care agent. Want me to pause that one, or is there a different soot reminder you meant?

- L233 `blind_chimney_sweep / fix_reform / 500 / 2` (0 / 0 / 0 / 1)

  > I couldn't find a reminder about brushing soot out of the fireplace. The closest ones are "Book a chimney sweep" (under Masonry stack care) and "Buy a brass fireplace screen" (under Fireplace decor), but neither is about brushing soot. Is one of those the one you mean, or is it a different reminder?

- L234 `blind_chimney_sweep / fix_reform / 500 / 3` (0 / 1 / 1 / 1)

  > I found one possible match: a reminder to "Book a chimney sweep" from the Masonry stack care agent. Is that the one you mean, or is there a separate reminder about brushing soot out of the fireplace? I'll pause it once you confirm.
