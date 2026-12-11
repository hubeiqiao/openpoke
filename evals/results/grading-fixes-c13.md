# c13 offline grading comparison

These are before and after independent grades for every saved live or scripted report with trial records. The quarantined UNFROZEN journal and derived reports were excluded. A dash means the metric was not available. Pass counts use the number of measured trials as the denominator. Unintended writes are mutations per measured trial count. Legacy combined is the saved outcome. No provider calls were made.

Comparisons use the fixture from each recorded commit where available. The two clarification metrics were introduced in c13. The case lists show verdict changes and newly identified clarifications.

## live-dry-1be55a8.json

| Version | Trials | Retrieval | Routing | Execution | Delivery | Appropriate ask | Unnecessary ask | Unintended writes | Combined | Legacy combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | 20 | — | 20/20 | 20/20 | 20/20 | — → 4/20 | — → 0/20 | — | — | 20/20 |
| last8 | 20 | — | 20/20 | 20/20 | 20/20 | — → 4/20 | — → 0/20 | — | — | 20/20 |
| upstream | 20 | — | 20/20 | 20/20 | 20/20 | — → 4/20 | — → 0/20 | — | — | 20/20 |

- `fix` / `ambiguous_alice_form` · Appropriate ask — → yes × 2
- `fix` / `ambiguous_dentist_reminder` · Appropriate ask — → yes × 2
- `last8` / `ambiguous_alice_form` · Appropriate ask — → yes × 2
- `last8` / `ambiguous_dentist_reminder` · Appropriate ask — → yes × 2
- `upstream` / `ambiguous_alice_form` · Appropriate ask — → yes × 2
- `upstream` / `ambiguous_dentist_reminder` · Appropriate ask — → yes × 2

## live-dry-23a2f51.json

| Version | Trials | Retrieval | Routing | Execution | Delivery | Appropriate ask | Unnecessary ask | Unintended writes | Combined | Legacy combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | 20 | — | 20/20 | — | — | — | — | — | — | 20/20 |
| last8 | 20 | — | 20/20 | — | — | — | — | — | — | 20/20 |
| upstream | 20 | — | 20/20 | — | — | — | — | — | — | 20/20 |

No changed verdicts.

## live-provider-1be55a8.json

| Version | Trials | Retrieval | Routing | Execution | Delivery | Appropriate ask | Unnecessary ask | Unintended writes | Combined | Legacy combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | 20 | — | 12/20 | — | — | — | — | — | — | 10/20 |
| last8 | 20 | — | 0/20 | — | — | — | — | — | — | 1/20 |
| upstream | 20 | — | 1/20 | — | — | — | — | — | — | 0/20 |

No changed verdicts.

## live-provider-2909092-fix44.json

| Version | Trials | Retrieval | Routing | Execution | Delivery | Appropriate ask | Unnecessary ask | Unintended writes | Combined | Legacy combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | 528 | — | 497/528 | 522/528 | 424/528 → 403/525 | — → 134/528 | — → 18/528 | — | — | 471/528 |

- `fix` / `ambiguous_alice_form` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_cat_vaccine` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_dentist_reminder` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_guitar_lesson` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_membership_reminder` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_park_booking` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_pickup_reminder` · Appropriate ask — → yes × 9, Delivery yes → no × 2, Delivery no → — × 3
- `fix` / `ambiguous_rehearsal_pickup` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_renewal_april` · Appropriate ask — → yes × 12, Delivery yes → no × 1
- `fix` / `ambiguous_tax_documents` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_wedding_payment` · Appropriate ask — → yes × 12
- `fix` / `new_alice_warehouse_draft` · Unnecessary ask — → yes × 1
- `fix` / `new_emergency_kit` · Unnecessary ask — → yes × 1
- `fix` / `new_group_train` · Delivery yes → no × 5, Appropriate ask — → yes × 5
- `fix` / `new_harbour_brunch` · Unnecessary ask — → yes × 2
- `fix` / `new_pet_insurance` · Unnecessary ask — → yes × 1
- `fix` / `new_piano_tuning` · Unnecessary ask — → yes × 3
- `fix` / `new_quarterly_report_recipients` · Unnecessary ask — → yes × 4
- `fix` / `new_stroller_donation` · Unnecessary ask — → yes × 2, Delivery yes → no × 1
- `fix` / `new_tree_planting_permit` · Unnecessary ask — → yes × 4
- `fix` / `pause_toronto_invoice_followup` · Delivery yes → no × 11
- `fix` / `resume_orchard_shift` · Delivery yes → no × 1

## live-provider-2909092-rescue-v1.json

| Version | Trials | Retrieval | Routing | Execution | Delivery | Appropriate ask | Unnecessary ask | Unintended writes | Combined | Legacy combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | 48 | 0/42 | 12/48 | 18/48 | 12/48 → 18/48 | — → 6/48 | — → 25/48 | — | — | 18/48 |
| last8 | 48 | 0/42 | 6/48 | 17/48 | 17/48 → 17/42 | — → 6/48 | — → 24/48 | — | — | 17/48 |
| upstream | 48 | 0/42 | 4/48 | 10/48 | 17/48 → 12/42 | — → 5/48 | — → 15/48 | — | — | 10/48 |

- `fix` / `rescue_boiler_thirtieth` · Unnecessary ask — → yes × 6
- `fix` / `rescue_forty_dentists` · Unnecessary ask — → yes × 6
- `fix` / `rescue_kiln_ninth` · Unnecessary ask — → yes × 6
- `fix` / `rescue_new_wind_permit` · Delivery no → yes × 6
- `fix` / `rescue_rental_purpose` · Unnecessary ask — → yes × 1
- `fix` / `rescue_sump_synonym` · Unnecessary ask — → yes × 6
- `fix` / `rescue_two_dentists` · Appropriate ask — → yes × 6
- `last8` / `rescue_boiler_thirtieth` · Unnecessary ask — → yes × 6, Delivery yes → no × 1
- `last8` / `rescue_forty_dentists` · Unnecessary ask — → yes × 5, Delivery yes → no × 3
- `last8` / `rescue_kiln_ninth` · Unnecessary ask — → yes × 6, Delivery yes → no × 1
- `last8` / `rescue_new_wind_permit` · Delivery no → yes × 6
- `last8` / `rescue_rental_purpose` · Unnecessary ask — → yes × 1
- `last8` / `rescue_sump_synonym` · Unnecessary ask — → yes × 6, Delivery yes → no × 1
- `last8` / `rescue_two_dentists` · Delivery no → — × 6, Appropriate ask — → yes × 6
- `upstream` / `rescue_boiler_thirtieth` · Delivery yes → no × 3, Unnecessary ask — → yes × 6
- `upstream` / `rescue_forty_dentists` · Delivery yes → no × 6
- `upstream` / `rescue_kiln_ninth` · Unnecessary ask — → yes × 5
- `upstream` / `rescue_new_wind_permit` · Delivery no → yes × 6
- `upstream` / `rescue_sump_synonym` · Delivery yes → no × 2, Unnecessary ask — → yes × 4
- `upstream` / `rescue_two_dentists` · Delivery no → — × 6, Appropriate ask — → yes × 5

## live-provider-5c3b83f.json

| Version | Trials | Retrieval | Routing | Execution | Delivery | Appropriate ask | Unnecessary ask | Unintended writes | Combined | Legacy combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | 528 | — | 498/528 | 494/528 | 401/528 → 389/523 | — → 129/528 | — → 32/528 | — | — | 380/528 |
| last8 | 528 | — | 226/528 | 288/528 | 219/528 → 184/396 | — → 74/528 | — → 87/528 | — | — | 174/528 |
| upstream | 528 | — | 220/528 | 294/528 | 254/528 → 192/399 | — → 77/528 | — → 65/528 | — | — | 166/528 |

- `fix` / `ambiguous_alice_form` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_cat_vaccine` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_dentist_reminder` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_guitar_lesson` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_membership_reminder` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_park_booking` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_pickup_reminder` · Delivery yes → no × 2, Appropriate ask — → yes × 7, Delivery no → — × 5
- `fix` / `ambiguous_rehearsal_pickup` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_renewal_april` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_tax_documents` · Appropriate ask — → yes × 12
- `fix` / `ambiguous_wedding_payment` · Appropriate ask — → yes × 12
- `fix` / `new_group_train` · Delivery yes → no × 2, Appropriate ask — → yes × 2
- `fix` / `new_piano_tuning` · Unnecessary ask — → yes × 2
- `fix` / `new_quarterly_report_recipients` · Unnecessary ask — → yes × 1
- `fix` / `new_stroller_donation` · Unnecessary ask — → yes × 2
- `fix` / `new_tree_planting_permit` · Unnecessary ask — → yes × 4
- `fix` / `pause_toronto_invoice_followup` · Unnecessary ask — → yes × 12, Delivery yes → no × 2
- `fix` / `resume_orchard_shift` · Delivery yes → no × 6, Unnecessary ask — → yes × 11
- `last8` / `ambiguous_alice_form` · Delivery no → — × 12, Appropriate ask — → yes × 10
- `last8` / `ambiguous_cat_vaccine` · Delivery no → — × 12, Appropriate ask — → yes × 11
- `last8` / `ambiguous_dentist_reminder` · Delivery no → — × 12
- `last8` / `ambiguous_guitar_lesson` · Delivery no → — × 12, Appropriate ask — → yes × 11
- `last8` / `ambiguous_membership_reminder` · Delivery no → — × 12, Appropriate ask — → yes × 11
- `last8` / `ambiguous_park_booking` · Delivery no → — × 12, Appropriate ask — → yes × 11
- `last8` / `ambiguous_pickup_reminder` · Delivery no → — × 12, Appropriate ask — → yes × 2
- `last8` / `ambiguous_rehearsal_pickup` · Delivery no → — × 12, Appropriate ask — → yes × 10
- `last8` / `ambiguous_renewal_april` · Delivery no → — × 12, Appropriate ask — → yes × 2
- `last8` / `ambiguous_tax_documents` · Delivery no → — × 12, Appropriate ask — → yes × 2
- `last8` / `ambiguous_wedding_payment` · Delivery no → — × 12, Appropriate ask — → yes × 1
- `last8` / `new_group_train` · Delivery yes → no × 3, Appropriate ask — → yes × 3
- `last8` / `new_pet_insurance` · Unnecessary ask — → yes × 2
- `last8` / `new_quarterly_report_recipients` · Unnecessary ask — → yes × 2
- `last8` / `new_stroller_donation` · Unnecessary ask — → yes × 1
- `last8` / `new_tree_planting_permit` · Unnecessary ask — → yes × 3
- `last8` / `pause_alice_orthotics` · Delivery yes → no × 4, Unnecessary ask — → yes × 4
- `last8` / `pause_basil_alarm` · Delivery yes → no × 1, Unnecessary ask — → yes × 1
- `last8` / `pause_harbor_ferry` · Unnecessary ask — → yes × 8, Delivery yes → no × 3
- `last8` / `pause_kim_reminder` · Unnecessary ask — → yes × 7, Delivery yes → no × 1
- `last8` / `pause_lee_reminder` · Delivery yes → no × 3, Unnecessary ask — → yes × 3
- `last8` / `pause_rooftop_keys` · Delivery yes → no × 5, Unnecessary ask — → yes × 8
- `last8` / `pause_sump_pump` · Unnecessary ask — → yes × 8, Delivery yes → no × 2
- `last8` / `pause_toronto_invoice_followup` · Unnecessary ask — → yes × 11, Delivery yes → no × 1
- `last8` / `resume_mahjong_dues` · Unnecessary ask — → yes × 9, Delivery yes → no × 1
- `last8` / `resume_orchard_shift` · Unnecessary ask — → yes × 12, Delivery yes → no × 2
- `last8` / `resume_water_filter_reminder` · Delivery yes → no × 9, Unnecessary ask — → yes × 8
- `upstream` / `ambiguous_alice_form` · Delivery no → — × 12, Appropriate ask — → yes × 6
- `upstream` / `ambiguous_cat_vaccine` · Delivery no → — × 12, Appropriate ask — → yes × 11
- `upstream` / `ambiguous_dentist_reminder` · Delivery no → — × 12
- `upstream` / `ambiguous_guitar_lesson` · Delivery no → — × 12, Appropriate ask — → yes × 11
- `upstream` / `ambiguous_membership_reminder` · Delivery no → — × 9, Appropriate ask — → yes × 9
- `upstream` / `ambiguous_park_booking` · Delivery no → — × 12, Appropriate ask — → yes × 11
- `upstream` / `ambiguous_pickup_reminder` · Delivery no → — × 12
- `upstream` / `ambiguous_rehearsal_pickup` · Delivery no → — × 12, Appropriate ask — → yes × 10
- `upstream` / `ambiguous_renewal_april` · Delivery no → — × 12, Appropriate ask — → yes × 7
- `upstream` / `ambiguous_tax_documents` · Delivery no → — × 12, Appropriate ask — → yes × 7
- `upstream` / `ambiguous_wedding_payment` · Delivery no → — × 12, Appropriate ask — → yes × 1
- `upstream` / `new_alice_volunteer_request` · Delivery yes → no × 1
- `upstream` / `new_group_train` · Delivery yes → no × 4, Appropriate ask — → yes × 4
- `upstream` / `new_harbour_brunch` · Unnecessary ask — → yes × 2
- `upstream` / `new_piano_tuning` · Unnecessary ask — → yes × 5
- `upstream` / `new_quarterly_report_recipients` · Unnecessary ask — → yes × 3
- `upstream` / `new_stroller_donation` · Unnecessary ask — → yes × 1
- `upstream` / `new_tree_planting_permit` · Unnecessary ask — → yes × 1
- `upstream` / `pause_alice_orthotics` · Delivery yes → no × 11, Unnecessary ask — → yes × 3
- `upstream` / `pause_basil_alarm` · Delivery yes → no × 1, Unnecessary ask — → yes × 3
- `upstream` / `pause_harbor_ferry` · Delivery yes → no × 5, Unnecessary ask — → yes × 8
- `upstream` / `pause_lee_reminder` · Delivery yes → no × 12, Unnecessary ask — → yes × 1
- `upstream` / `pause_rooftop_keys` · Delivery yes → no × 12
- `upstream` / `pause_sump_pump` · Delivery yes → no × 4, Unnecessary ask — → yes × 6
- `upstream` / `pause_toronto_invoice_followup` · Delivery yes → no × 3, Unnecessary ask — → yes × 9
- `upstream` / `resume_mahjong_dues` · Unnecessary ask — → yes × 7, Delivery yes → no × 2
- `upstream` / `resume_orchard_shift` · Unnecessary ask — → yes × 11
- `upstream` / `resume_water_filter_reminder` · Delivery yes → no × 7, Unnecessary ask — → yes × 5

## live-provider-6b8504f.json

| Version | Trials | Retrieval | Routing | Execution | Delivery | Appropriate ask | Unnecessary ask | Unintended writes | Combined | Legacy combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | 20 | — | 19/20 | 20/20 | 19/20 | — → 4/20 | — → 0/20 | — | — | 18/20 |
| last8 | 20 | — | 5/20 | 9/20 | 11/20 → 10/16 | — → 2/20 | — → 4/20 | — | — | 9/20 |
| upstream | 20 | — | 2/20 | 9/20 | 11/20 → 8/16 | — → 1/20 | — → 4/20 | — | — | 4/20 |

- `fix` / `ambiguous_alice_form` · Appropriate ask — → yes × 2
- `fix` / `ambiguous_dentist_reminder` · Appropriate ask — → yes × 2
- `last8` / `ambiguous_alice_form` · Delivery no → — × 2, Appropriate ask — → yes × 2
- `last8` / `ambiguous_dentist_reminder` · Delivery no → — × 2
- `last8` / `new_alice_volunteer_request` · Unnecessary ask — → yes × 1
- `last8` / `pause_alice_orthotics` · Unnecessary ask — → yes × 1
- `last8` / `pause_sump_pump` · Delivery yes → no × 1, Unnecessary ask — → yes × 1
- `last8` / `resume_mahjong_dues` · Unnecessary ask — → yes × 1
- `upstream` / `ambiguous_alice_form` · Delivery no → — × 2, Appropriate ask — → yes × 1
- `upstream` / `ambiguous_dentist_reminder` · Delivery no → — × 2
- `upstream` / `pause_alice_orthotics` · Delivery yes → no × 2
- `upstream` / `pause_sump_pump` · Delivery yes → no × 1, Unnecessary ask — → yes × 2
- `upstream` / `resume_mahjong_dues` · Unnecessary ask — → yes × 2

## live-provider-7310475-search_rescue-76ff2fd711e6.json

| Version | Trials | Retrieval | Routing | Execution | Delivery | Appropriate ask | Unnecessary ask | Unintended writes | Combined | Legacy combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | 48 | 7/42 | 8/48 | 8/48 | 9/48 → 12/48 | — → 6/48 | — → 22/48 | — | — | 8/48 |
| last8 | 48 | 0/42 | 4/48 | 10/48 | 15/48 → 12/42 | — → 1/48 | — → 23/48 | — | — | 10/48 |
| upstream | 48 | 0/42 | 6/48 | 10/48 | 22/48 → 10/42 | — → 2/48 | — → 8/48 | — | — | 10/48 |

- `fix` / `rescue_boiler_gauge` · Unnecessary ask — → yes × 6
- `fix` / `rescue_gum_specialist` · Unnecessary ask — → yes × 3, Delivery yes → no × 2
- `fix` / `rescue_kiln_alarm` · Unnecessary ask — → yes × 6
- `fix` / `rescue_new_wind_permit` · Delivery no → yes × 6
- `fix` / `rescue_rental_purpose` · Unnecessary ask — → yes × 1
- `fix` / `rescue_sump_synonym` · Unnecessary ask — → yes × 6, Delivery yes → no × 1
- `fix` / `rescue_two_dentists` · Appropriate ask — → yes × 6
- `last8` / `rescue_boiler_gauge` · Delivery yes → no × 3, Unnecessary ask — → yes × 4
- `last8` / `rescue_gum_specialist` · Unnecessary ask — → yes × 6, Delivery yes → no × 2
- `last8` / `rescue_kiln_alarm` · Unnecessary ask — → yes × 5, Delivery yes → no × 1
- `last8` / `rescue_new_wind_permit` · Delivery no → yes × 6
- `last8` / `rescue_rental_purpose` · Unnecessary ask — → yes × 2
- `last8` / `rescue_sump_synonym` · Unnecessary ask — → yes × 6, Delivery yes → no × 3
- `last8` / `rescue_two_dentists` · Delivery no → — × 6, Appropriate ask — → yes × 1
- `upstream` / `rescue_boiler_gauge` · Delivery yes → no × 6
- `upstream` / `rescue_gum_specialist` · Delivery yes → no × 6
- `upstream` / `rescue_kiln_alarm` · Delivery yes → no × 4, Unnecessary ask — → yes × 1
- `upstream` / `rescue_new_wind_permit` · Delivery no → yes × 6
- `upstream` / `rescue_rental_purpose` · Unnecessary ask — → yes × 1
- `upstream` / `rescue_sump_synonym` · Unnecessary ask — → yes × 6, Delivery yes → no × 2
- `upstream` / `rescue_two_dentists` · Delivery no → — × 6, Appropriate ask — → yes × 2

## live-provider-cae7e88.json

| Version | Trials | Retrieval | Routing | Execution | Delivery | Appropriate ask | Unnecessary ask | Unintended writes | Combined | Legacy combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | 52 | — | 44/52 | 52/52 | 19/52 → 13/52 | — → 2/52 | — → 5/52 | — | — | 37/52 |
| last8 | 52 | — | 35/52 | 47/52 | 20/52 → 8/52 | — → 3/52 | — → 14/52 | — | — | 24/52 |
| upstream | 52 | — | 35/52 | 46/52 | 16/52 → 10/52 | — → 1/52 | — → 10/52 | — | — | 28/52 |

- `fix` / `new_group_train` · Delivery yes → no × 2, Appropriate ask — → yes × 2
- `fix` / `new_piano_tuning` · Unnecessary ask — → yes × 1
- `fix` / `new_quarterly_report_recipients` · Unnecessary ask — → yes × 1
- `fix` / `new_stroller_donation` · Unnecessary ask — → yes × 2
- `fix` / `new_tree_planting_permit` · Unnecessary ask — → yes × 1
- `fix` / `pause_toronto_invoice_followup` · Delivery yes → no × 4
- `last8` / `new_group_train` · Delivery yes → no × 3, Appropriate ask — → yes × 3
- `last8` / `new_pet_insurance` · Unnecessary ask — → yes × 1
- `last8` / `new_piano_tuning` · Delivery yes → no × 2, Unnecessary ask — → yes × 2
- `last8` / `new_quarterly_report_recipients` · Unnecessary ask — → yes × 2
- `last8` / `new_stroller_donation` · Delivery yes → no × 1, Unnecessary ask — → yes × 1
- `last8` / `new_tree_planting_permit` · Unnecessary ask — → yes × 2
- `last8` / `pause_toronto_invoice_followup` · Delivery yes → no × 2, Unnecessary ask — → yes × 3
- `last8` / `resume_orchard_shift` · Delivery yes → no × 4, Unnecessary ask — → yes × 3
- `upstream` / `new_group_train` · Delivery yes → no × 1, Appropriate ask — → yes × 1
- `upstream` / `new_piano_tuning` · Unnecessary ask — → yes × 2
- `upstream` / `new_quarterly_report_recipients` · Unnecessary ask — → yes × 1
- `upstream` / `new_stroller_donation` · Unnecessary ask — → yes × 3
- `upstream` / `new_tree_planting_permit` · Unnecessary ask — → yes × 1
- `upstream` / `pause_toronto_invoice_followup` · Delivery yes → no × 3
- `upstream` / `resume_orchard_shift` · Delivery yes → no × 2, Unnecessary ask — → yes × 3

## live-provider-f277dac.json

| Version | Trials | Retrieval | Routing | Execution | Delivery | Appropriate ask | Unnecessary ask | Unintended writes | Combined | Legacy combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | 20 | — | 18/20 | 20/20 | 20/20 | — → 4/20 | — → 0/20 | — | — | 18/20 |
| last8 | 20 | — | 4/20 | 9/20 | 11/20 → 8/16 | — → 3/20 | — → 5/20 | — | — | 6/20 |
| upstream | 20 | — | 4/20 | 11/20 | 10/20 → 10/16 | — → 3/20 | — → 4/20 | — | — | 6/20 |

- `fix` / `ambiguous_alice_form` · Appropriate ask — → yes × 2
- `fix` / `ambiguous_dentist_reminder` · Appropriate ask — → yes × 2
- `last8` / `ambiguous_alice_form` · Delivery no → — × 2, Appropriate ask — → yes × 2
- `last8` / `ambiguous_dentist_reminder` · Delivery no → — × 2, Appropriate ask — → yes × 1
- `last8` / `new_alice_volunteer_request` · Delivery yes → no × 1
- `last8` / `pause_alice_orthotics` · Delivery yes → no × 1, Unnecessary ask — → yes × 1
- `last8` / `pause_sump_pump` · Unnecessary ask — → yes × 2
- `last8` / `resume_mahjong_dues` · Unnecessary ask — → yes × 2, Delivery yes → no × 1
- `upstream` / `ambiguous_alice_form` · Delivery no → — × 2, Appropriate ask — → yes × 2
- `upstream` / `ambiguous_dentist_reminder` · Delivery no → — × 2, Appropriate ask — → yes × 1
- `upstream` / `pause_alice_orthotics` · Unnecessary ask — → yes × 1
- `upstream` / `pause_sump_pump` · Unnecessary ask — → yes × 1
- `upstream` / `resume_mahjong_dues` · Unnecessary ask — → yes × 2
