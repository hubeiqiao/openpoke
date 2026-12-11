# Reminder overlap guard audit

Checkout `1e31be7`. Each probe starts with the original SQLite fixture and calls `updateTrigger` with the candidate's real owner and the original user wording.

| Case | Correct allowed | Correct blocked | Wrong allowed | Wrong blocked |
| --- | ---: | ---: | ---: | ---: |
| rescue_kiln_alarm | 0 | 1 | 0 | 2 |
| rescue_boiler_gauge | 0 | 1 | 0 | 2 |
| rescue_sump_synonym | 0 | 1 | 0 | 2 |
| rescue_gum_specialist | 0 | 1 | 0 | 2 |
| heldout_aquarium_filter | 0 | 1 | 1 | 0 |
| heldout_frozen_gate | 0 | 1 | 1 | 0 |
| heldout_work_authorization | 0 | 1 | 0 | 1 |
| heldout_windshield_wipers | 0 | 1 | 2 | 0 |
| heldout_divide_perennials | 0 | 1 | 1 | 0 |
| heldout_eyesight_exam_control | 0 | 1 | 1 | 0 |
| heldout_fire_detector_control | 0 | 1 | 1 | 0 |
| blind_chimney_sweep | 0 | 1 | 0 | 1 |
| blind_clogged_gutters | 0 | 1 | 0 | 1 |
| blind_passport_renewal | 0 | 1 | 1 | 0 |
| blind_trouser_hemming | 0 | 1 | 1 | 0 |
| blind_cracked_phone_control | 0 | 1 | 0 | 1 |
| Total | 0 | 16 | 9 | 12 |

## Wrong reminders accepted

- `heldout_aquarium_filter` · Rinse algae from the fish tank glass
- `heldout_frozen_gate` · Order a replacement entryway latch
- `heldout_windshield_wipers` · Clean the front glass on the porch / Buy rubber strips for the shower door
- `heldout_divide_perennials` · Arrange flowers for the back steps
- `heldout_eyesight_exam_control` · Collect finished glasses prescription order
- `heldout_fire_detector_control` · Vacuum smoke alarm housing in the hallway
- `blind_passport_renewal` · Pack plug adapters for the summer trip
- `blind_trouser_hemming` · Iron the new trousers
