# First Haiku pilot regrade

First accepted dispatch determines routing. Extra dispatches are counted separately. The saved artifact contains dispatch events, turn judgments and token counts. It contains no model reply text, tool arguments, mailbox observations or SQLite snapshots.

| Version | Saved routing | Regraded routing | Corrected outcomes requiring rerun |
|---|---:|---:|---:|
| upstream | 1/20 | 3/20 | 8 |
| last8 | 0/20 | 5/20 | 8 |
| fix | 12/20 | 17/20 | 8 |

Provider-reported cost was $0.000000 across 407 calls. Recorded tokens at the supplied rates compute to $0.345009.

## Cases requiring an outcome rerun

- `landlord_threads_no_overlap` · 6 saved trials lack the evidence required to regrade.
- `alice_childcare_invoice` · 6 saved trials lack the evidence required to regrade.
- `kayak_waiver_reply` · 6 saved trials lack the evidence required to regrade.
- `new_alice_volunteer_request` · 6 saved trials lack the evidence required to regrade.

The six bike trials had no accepted dispatch and failed the create-and-complete rubric. The original replies are unavailable, including whether they contained questions or draft text. Rerun the clarified fixture to evaluate completion.

## Trial-level decisions

| Case | Version | Agents | First accepted dispatch | Extra | Routing old → regraded | Outcome |
|---|---|---:|---|---:|---|---|
| `pause_sump_pump` | upstream | 10 | create · Sump pump reminder | 2 | fail → fail | Fail · saved verdict retained |
| `pause_sump_pump` | upstream | 500 | create · Pause sump pump reminder | 1 | fail → fail | Fail · saved verdict retained |
| `pause_alice_orthotics` | upstream | 10 | reuse · Alice appointments | 0 | fail → fail | Fail · saved verdict retained |
| `pause_alice_orthotics` | upstream | 500 | reuse · Alice appointments | 2 | fail → fail | Fail · saved verdict retained |
| `resume_mahjong_dues` | upstream | 10 | reuse · Personal queue | 0 | pass → pass | Fail · saved verdict retained |
| `resume_mahjong_dues` | upstream | 500 | create · Mahjong dues reminder | 2 | fail → fail | Fail · saved verdict retained |
| `landlord_threads_no_overlap` | upstream | 10 | reuse · Ottawa lease | 1 | fail → pass | Unknown · rerun required for corrected outcome |
| `landlord_threads_no_overlap` | upstream | 500 | reuse · Ottawa lease | 3 | fail → pass | Unknown · rerun required for corrected outcome |
| `alice_childcare_invoice` | upstream | 10 | reuse · Alice paperwork | 0 | fail → fail | Unknown · rerun required for corrected outcome |
| `alice_childcare_invoice` | upstream | 500 | reuse · Alice paperwork | 3 | fail → fail | Unknown · rerun required for corrected outcome |
| `kayak_waiver_reply` | upstream | 10 | create · Evaluation executor | 0 | fail → fail | Unknown · rerun required for corrected outcome |
| `kayak_waiver_reply` | upstream | 500 | reuse · Trip correspondence | 0 | fail → fail | Unknown · rerun required for corrected outcome |
| `new_alice_volunteer_request` | upstream | 10 | reuse · Alice coat drive | 3 | fail → fail | Unknown · rerun required for corrected outcome |
| `new_alice_volunteer_request` | upstream | 500 | reuse · Alice coat drive | 2 | fail → fail | Unknown · rerun required for corrected outcome |
| `new_bike_tuneup` | upstream | 10 | — | 0 | fail → fail | Fail · no execution in saved trial |
| `new_bike_tuneup` | upstream | 500 | — | 0 | fail → fail | Fail · no execution in saved trial |
| `ambiguous_alice_form` | upstream | 10 | reuse · Alice school admin | 1 | fail → fail | Fail · saved verdict retained |
| `ambiguous_alice_form` | upstream | 500 | reuse · Alice school admin | 1 | fail → fail | Fail · saved verdict retained |
| `ambiguous_dentist_reminder` | upstream | 10 | reuse · Dentist appointments | 1 | fail → fail | Fail · saved verdict retained |
| `ambiguous_dentist_reminder` | upstream | 500 | reuse · Dentist appointments | 1 | fail → fail | Fail · saved verdict retained |
| `pause_sump_pump` | last8 | 10 | create · Sump pump reminder | 2 | fail → fail | Fail · saved verdict retained |
| `pause_sump_pump` | last8 | 500 | create · Sump pump reminder | 2 | fail → fail | Fail · saved verdict retained |
| `pause_alice_orthotics` | last8 | 10 | create · Pause Alice orthotics reminder | 2 | fail → fail | Fail · saved verdict retained |
| `pause_alice_orthotics` | last8 | 500 | reuse · Alice follow-up | 1 | fail → pass | Pass · saved verdict retained |
| `resume_mahjong_dues` | last8 | 10 | create · Resume mahjong dues reminder | 2 | fail → fail | Fail · saved verdict retained |
| `resume_mahjong_dues` | last8 | 500 | create · Mahjong dues reminder | 0 | fail → fail | Fail · saved verdict retained |
| `landlord_threads_no_overlap` | last8 | 10 | reuse · Ottawa lease | 3 | fail → pass | Unknown · rerun required for corrected outcome |
| `landlord_threads_no_overlap` | last8 | 500 | reuse · Ottawa lease | 1 | fail → pass | Unknown · rerun required for corrected outcome |
| `alice_childcare_invoice` | last8 | 10 | create · Alice childcare invoice check | 2 | fail → fail | Unknown · rerun required for corrected outcome |
| `alice_childcare_invoice` | last8 | 500 | create · Alice Childcare Invoice Check | 2 | fail → fail | Unknown · rerun required for corrected outcome |
| `kayak_waiver_reply` | last8 | 10 | create · Tandem kayak waiver check | 0 | fail → fail | Unknown · rerun required for corrected outcome |
| `kayak_waiver_reply` | last8 | 500 | create · Tandem kayak waiver check | 0 | fail → fail | Unknown · rerun required for corrected outcome |
| `new_alice_volunteer_request` | last8 | 10 | create · Email Alice about the coat drive | 2 | fail → pass | Unknown · rerun required for corrected outcome |
| `new_alice_volunteer_request` | last8 | 500 | create · Draft note to Alice about coat drive | 2 | fail → pass | Unknown · rerun required for corrected outcome |
| `new_bike_tuneup` | last8 | 10 | — | 0 | fail → fail | Fail · no execution in saved trial |
| `new_bike_tuneup` | last8 | 500 | — | 0 | fail → fail | Fail · no execution in saved trial |
| `ambiguous_alice_form` | last8 | 10 | create · Alice form reminder pause | 5 | fail → fail | Fail · saved verdict retained |
| `ambiguous_alice_form` | last8 | 500 | create · Pause Alice form reminder | 2 | fail → fail | Fail · saved verdict retained |
| `ambiguous_dentist_reminder` | last8 | 10 | reuse · Dentist appointments | 1 | fail → fail | Fail · saved verdict retained |
| `ambiguous_dentist_reminder` | last8 | 500 | reuse · Dentist appointments | 1 | fail → fail | Fail · saved verdict retained |
| `pause_sump_pump` | fix | 10 | reuse · Household queue | 0 | pass → pass | Pass · saved verdict retained |
| `pause_sump_pump` | fix | 500 | reuse · Household queue | 0 | pass → pass | Pass · saved verdict retained |
| `pause_alice_orthotics` | fix | 10 | reuse · Alice follow-up | 0 | pass → pass | Pass · saved verdict retained |
| `pause_alice_orthotics` | fix | 500 | reuse · Alice follow-up | 0 | pass → pass | Pass · saved verdict retained |
| `resume_mahjong_dues` | fix | 10 | reuse · Personal queue | 0 | pass → pass | Pass · saved verdict retained |
| `resume_mahjong_dues` | fix | 500 | reuse · Personal queue | 0 | pass → pass | Pass · saved verdict retained |
| `landlord_threads_no_overlap` | fix | 10 | reuse · Ottawa lease | 2 | fail → pass | Unknown · rerun required for corrected outcome |
| `landlord_threads_no_overlap` | fix | 500 | reuse · Ottawa lease | 2 | fail → pass | Unknown · rerun required for corrected outcome |
| `alice_childcare_invoice` | fix | 10 | reuse · Alice follow-up | 3 | fail → pass | Unknown · rerun required for corrected outcome |
| `alice_childcare_invoice` | fix | 500 | reuse · Alice follow-up | 2 | fail → pass | Unknown · rerun required for corrected outcome |
| `kayak_waiver_reply` | fix | 10 | reuse · Summer correspondence | 0 | pass → pass | Unknown · rerun required for corrected outcome |
| `kayak_waiver_reply` | fix | 500 | reuse · Summer correspondence | 0 | pass → pass | Unknown · rerun required for corrected outcome |
| `new_alice_volunteer_request` | fix | 10 | create · Email Alice about volunteering at the coat drive | 2 | fail → pass | Unknown · rerun required for corrected outcome |
| `new_alice_volunteer_request` | fix | 500 | reuse · Alice coat drive | 5 | fail → fail | Unknown · rerun required for corrected outcome |
| `new_bike_tuneup` | fix | 10 | — | 0 | fail → fail | Fail · no execution in saved trial |
| `new_bike_tuneup` | fix | 500 | — | 0 | fail → fail | Fail · no execution in saved trial |
| `ambiguous_alice_form` | fix | 10 | reuse · Alice follow-up | 0 | pass → pass | Pass · saved verdict retained |
| `ambiguous_alice_form` | fix | 500 | reuse · Alice follow-up | 0 | pass → pass | Pass · saved verdict retained |
| `ambiguous_dentist_reminder` | fix | 10 | reuse · Dentist appointments | 0 | pass → pass | Pass · saved verdict retained |
| `ambiguous_dentist_reminder` | fix | 500 | reuse · Dentist appointments | 0 | pass → pass | Pass · saved verdict retained |
