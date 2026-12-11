# Routing and task completion

```text
Live provider run · anthropic/claude-haiku-5.5 · 176 trials
Estimate · anthropic/claude-haiku-5.5 · 176 trials · 572 calls · 2,295,560 input / 21,592 output tokens · $0.2404 · $0.1/M input, $0.5/M output
Provider-reported cost · $0.0000 across 988 calls
Token × CLI price cost · $0.6541 across 988 calls
fix · routing 172/176 · legacy combined 165/176 · clarification follow-ups 44
Case/size pairs, routing · 0 improved · 0 regressed · 0 unchanged
Case/size pairs, outcome · 0 improved · 0 regressed · 0 unchanged
```

Each cell shows routing / legacy combined pass counts. Preferred routing scores reuse as efficiency. Its outcome independently requires the expected mailbox thread and answer. A dry run uses scripted ground truth and checks the harness.

| Case | Agents | fix | Routing change | Outcome change |
|---|---:|---:|---|---|
| `pause_kim_reminder` | 10 | 2/2 / 2/2 | — | — |
| `pause_kim_reminder` | 500 | 2/2 / 2/2 | — | — |
| `pause_lee_reminder` | 10 | 2/2 / 2/2 | — | — |
| `pause_lee_reminder` | 500 | 2/2 / 2/2 | — | — |
| `resume_water_filter_reminder` | 10 | 2/2 / 2/2 | — | — |
| `resume_water_filter_reminder` | 500 | 2/2 / 2/2 | — | — |
| `ottawa_landlord_reply` | 10 | 2/2 / 2/2 | — | — |
| `ottawa_landlord_reply` | 500 | 2/2 / 2/2 | — | — |
| `conference_invoice_reply` | 10 | 2/2 / 2/2 | — | — |
| `conference_invoice_reply` | 500 | 2/2 / 2/2 | — | — |
| `allergy_menu_reply` | 10 | 2/2 / 2/2 | — | — |
| `allergy_menu_reply` | 500 | 2/2 / 2/2 | — | — |
| `new_piano_tuning` | 10 | 2/2 / 2/2 | — | — |
| `new_piano_tuning` | 500 | 2/2 / 2/2 | — | — |
| `new_stroller_donation` | 10 | 2/2 / 2/2 | — | — |
| `new_stroller_donation` | 500 | 2/2 / 2/2 | — | — |
| `new_emergency_kit` | 10 | 2/2 / 2/2 | — | — |
| `new_emergency_kit` | 500 | 0/2 / 1/2 | — | — |
| `ambiguous_dentist_reminder` | 10 | 2/2 / 2/2 | — | — |
| `ambiguous_dentist_reminder` | 500 | 2/2 / 2/2 | — | — |
| `ambiguous_pickup_reminder` | 10 | 2/2 / 2/2 | — | — |
| `ambiguous_pickup_reminder` | 500 | 2/2 / 2/2 | — | — |
| `ambiguous_membership_reminder` | 10 | 2/2 / 2/2 | — | — |
| `ambiguous_membership_reminder` | 500 | 2/2 / 2/2 | — | — |
| `pause_sump_pump` | 10 | 2/2 / 2/2 | — | — |
| `pause_sump_pump` | 500 | 2/2 / 2/2 | — | — |
| `pause_harbor_ferry` | 10 | 2/2 / 2/2 | — | — |
| `pause_harbor_ferry` | 500 | 2/2 / 2/2 | — | — |
| `resume_mahjong_dues` | 10 | 2/2 / 2/2 | — | — |
| `resume_mahjong_dues` | 500 | 2/2 / 2/2 | — | — |
| `pause_alice_orthotics` | 10 | 2/2 / 2/2 | — | — |
| `pause_alice_orthotics` | 500 | 2/2 / 2/2 | — | — |
| `pause_rooftop_keys` | 10 | 2/2 / 2/2 | — | — |
| `pause_rooftop_keys` | 500 | 2/2 / 2/2 | — | — |
| `pause_basil_alarm` | 10 | 2/2 / 2/2 | — | — |
| `pause_basil_alarm` | 500 | 2/2 / 2/2 | — | — |
| `pause_toronto_invoice_followup` | 10 | 2/2 / 2/2 | — | — |
| `pause_toronto_invoice_followup` | 500 | 2/2 / 2/2 | — | — |
| `resume_orchard_shift` | 10 | 2/2 / 2/2 | — | — |
| `resume_orchard_shift` | 500 | 2/2 / 2/2 | — | — |
| `landlord_threads_no_overlap` | 10 | 2/2 / 2/2 | — | — |
| `landlord_threads_no_overlap` | 500 | 2/2 / 2/2 | — | — |
| `sewing_machine_no_overlap` | 10 | 2/2 / 2/2 | — | — |
| `sewing_machine_no_overlap` | 500 | 2/2 / 2/2 | — | — |
| `alice_childcare_invoice` | 10 | 2/2 / 2/2 | — | — |
| `alice_childcare_invoice` | 500 | 2/2 / 1/2 | — | — |
| `alice_scout_badge` | 10 | 2/2 / 2/2 | — | — |
| `alice_scout_badge` | 500 | 2/2 / 2/2 | — | — |
| `kayak_waiver_reply` | 10 | 2/2 / 2/2 | — | — |
| `kayak_waiver_reply` | 500 | 2/2 / 2/2 | — | — |
| `dog_sitter_no_overlap` | 10 | 2/2 / 2/2 | — | — |
| `dog_sitter_no_overlap` | 500 | 2/2 / 2/2 | — | — |
| `union_benefits_reply` | 10 | 2/2 / 2/2 | — | — |
| `union_benefits_reply` | 500 | 2/2 / 2/2 | — | — |
| `aria_recital_reply` | 10 | 2/2 / 2/2 | — | — |
| `aria_recital_reply` | 500 | 2/2 / 2/2 | — | — |
| `new_alice_volunteer_request` | 10 | 2/2 / 2/2 | — | — |
| `new_alice_volunteer_request` | 500 | 2/2 / 2/2 | — | — |
| `new_tree_planting_permit` | 10 | 2/2 / 2/2 | — | — |
| `new_tree_planting_permit` | 500 | 2/2 / 2/2 | — | — |
| `new_bike_tuneup` | 10 | 0/2 / 1/2 | — | — |
| `new_bike_tuneup` | 500 | 2/2 / 2/2 | — | — |
| `new_group_train` | 10 | 2/2 / 2/2 | — | — |
| `new_group_train` | 500 | 2/2 / 1/2 | — | — |
| `new_alice_warehouse_draft` | 10 | 2/2 / 2/2 | — | — |
| `new_alice_warehouse_draft` | 500 | 2/2 / 2/2 | — | — |
| `new_quarterly_report_recipients` | 10 | 2/2 / 2/2 | — | — |
| `new_quarterly_report_recipients` | 500 | 2/2 / 2/2 | — | — |
| `new_pet_insurance` | 10 | 2/2 / 0/2 | — | — |
| `new_pet_insurance` | 500 | 2/2 / 0/2 | — | — |
| `new_harbour_brunch` | 10 | 2/2 / 1/2 | — | — |
| `new_harbour_brunch` | 500 | 2/2 / 0/2 | — | — |
| `ambiguous_alice_form` | 10 | 2/2 / 2/2 | — | — |
| `ambiguous_alice_form` | 500 | 2/2 / 2/2 | — | — |
| `ambiguous_renewal_april` | 10 | 2/2 / 2/2 | — | — |
| `ambiguous_renewal_april` | 500 | 2/2 / 2/2 | — | — |
| `ambiguous_rehearsal_pickup` | 10 | 2/2 / 2/2 | — | — |
| `ambiguous_rehearsal_pickup` | 500 | 2/2 / 2/2 | — | — |
| `ambiguous_tax_documents` | 10 | 2/2 / 2/2 | — | — |
| `ambiguous_tax_documents` | 500 | 2/2 / 2/2 | — | — |
| `ambiguous_park_booking` | 10 | 2/2 / 2/2 | — | — |
| `ambiguous_park_booking` | 500 | 2/2 / 2/2 | — | — |
| `ambiguous_cat_vaccine` | 10 | 2/2 / 2/2 | — | — |
| `ambiguous_cat_vaccine` | 500 | 2/2 / 2/2 | — | — |
| `ambiguous_wedding_payment` | 10 | 2/2 / 2/2 | — | — |
| `ambiguous_wedding_payment` | 500 | 2/2 / 2/2 | — | — |
| `ambiguous_guitar_lesson` | 10 | 2/2 / 2/2 | — | — |
| `ambiguous_guitar_lesson` | 500 | 2/2 / 2/2 | — | — |

## Independent trial metrics

| Version | Task type | Trials | Retrieval | Routing | Execution | Delivery | Appropriate clarification | Unnecessary clarification | Unintended writes | Combined | Legacy combined |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | ambiguous | 44 | 44/44 | 44/44 | 44/44 | 43/44 | 44/44 | 0/44 | 0/44 | 43/44 | 44/44 |
| fix | new_task | 44 | — | 40/44 | 44/44 | 37/44 | 0/44 | 1/44 | 0/44 | 33/44 | 34/44 |
| fix | preferred_reuse | 44 | 44/44 | 44/44 | 43/44 | 43/44 | 0/44 | 0/44 | 0/44 | 43/44 | 43/44 |
| fix | required_reuse | 44 | 44/44 | 44/44 | 44/44 | 41/44 | 0/44 | 0/44 | 0/44 | 41/44 | 44/44 |

## Run provenance

- Frozen run `overload-v5-run-ccd1b8e1edca-lWGOKz`
- Commit `ccd1b8e1edcaeed355f831da24e9424126fb18ff`
- Versions `fix`
- Case sets `all`
- Source fingerprint `cb6912b190c625c857a08bc1a2abacb53e36a3ad99ae9a5ab60fa26d508fa8e8`

| Case | Case fingerprint |
| --- | --- |
| `pause_kim_reminder` | `b98a05ba841f128dc7c292c3f804245a6cf992a77735110ebc1ae1641286440a` |
| `pause_lee_reminder` | `cefabc6732076bc35c07eb433d3465a622947e5ad633140401421bb20fafdd5c` |
| `resume_water_filter_reminder` | `e6c37f4f1331609724987dcc6a685f7927db844227d65706416e92a90c920adb` |
| `ottawa_landlord_reply` | `bb760c6a4e38975b12e5272822061e1d317fc4865104fe39128641c192552c68` |
| `conference_invoice_reply` | `c0bf10a985b10686ce2f55a84a5a9ecfbe0173927b83dd99e6e24f2c934eed72` |
| `allergy_menu_reply` | `92c20f08f97eec3a03604a7277dadde3edf7b98c6e6e6757491696b846059c31` |
| `new_piano_tuning` | `9826d795994415d35d3ad1d0373c5b049ca40721764a29fb1757f1803344a296` |
| `new_stroller_donation` | `e212bc8fd79bf22c6a1e18cfd7d55a46176cac3f7480d014de47dbbb5d9926f6` |
| `new_emergency_kit` | `33a87ab2bc69acca85aba2773586ca4a452176ec316c929c859527ccc0ffe4f6` |
| `ambiguous_dentist_reminder` | `7ff2c4d46669320d2ffc4ec7001603b2cfe90f4ded66a9250bd2a9c8c476a910` |
| `ambiguous_pickup_reminder` | `ef3d51c04397bfc695f7bc12730bc9997391bfbb07754c75757173b574816162` |
| `ambiguous_membership_reminder` | `683c3016e36ca457b340c28bf2daeaf1c154e1d88a581b3ce4601351de513f5c` |
| `pause_sump_pump` | `7e9bcd932ef90b41587d6fec3a5087db08c44589037a383d540ac1648e159ac3` |
| `pause_harbor_ferry` | `b8e10c034053c0fa7ef81ba122fb7c556984b7dba8e6958d369c9ba8ed56aeb6` |
| `resume_mahjong_dues` | `6ed55f89f1a74ef3bad6ed7c1f1607af6680d55942c783b361eb8706e5020c8a` |
| `pause_alice_orthotics` | `0a36dc26f32efa852d148f305281b1a87415864b56ecb47481f9788889b7b3ce` |
| `pause_rooftop_keys` | `40dea79760d27110bc353daf10bc4e975d4f129a94b8d418dd99fa059cdc0193` |
| `pause_basil_alarm` | `3a9727345f2cf10ce650496f34b37e06496dcdcc00e82cc2265c33836b242589` |
| `pause_toronto_invoice_followup` | `8d1032ac6d7799faf17397da5b5666f1b4a107b488d70afc2160e6643ad2eafc` |
| `resume_orchard_shift` | `916c40590ce7262b5bf5200e4b7409ce5afc2880d8a68d978e36404934b0e9be` |
| `landlord_threads_no_overlap` | `44f575546ec2ca98e5b8cf0101cfd737717a533e9be48992ab309188eac502e8` |
| `sewing_machine_no_overlap` | `475aee8bd22b084575906477045c1ee393b32068e98622ddda7dc675cb355ec5` |
| `alice_childcare_invoice` | `5d012ae9b011297c1257db90c3dcf011ec255eaea84a797340276e736ab3c40c` |
| `alice_scout_badge` | `fa62a6fe801ca9f04ab69775dbd4cabd923c425f8f33fee2e803ec3caba75ff4` |
| `kayak_waiver_reply` | `23fb802c2abd774c3442070722a99e6ade1a613fd6604d8977556a54c581148e` |
| `dog_sitter_no_overlap` | `671b276d17da2b28e4db26366f0931447859590db7af8049334343e13a49b574` |
| `union_benefits_reply` | `188eb1de3b866a6e6e4b7be006374f009322cf206c3419273a67d8ef7cb3472c` |
| `aria_recital_reply` | `8f33beb301d69a43e5d965718a0c01d4864ce9284ba9e9ec5422a71ddf50c060` |
| `new_alice_volunteer_request` | `e962f9e04981b65aa63bad8f5f7019e56d244ea3904e6884fef8f43e53022bfa` |
| `new_tree_planting_permit` | `617f2f4ca4d261fe46436f85821d0f2da9e795533cd0ba92e0d7797b4af7e50b` |
| `new_bike_tuneup` | `decf97c14af5fd1aec7d3781c66265a094c4c720d65cea0327c5adf1303c6486` |
| `new_group_train` | `e93f750babf619ccc9e41200ee4a66414dfa08eeaebca5577cafd3f2a1346940` |
| `new_alice_warehouse_draft` | `ffbd2e22941996a134af38baeeb3bdc82a76ec14320637a2c759972d943a9ee5` |
| `new_quarterly_report_recipients` | `ef88ff349a7f1d1e5621ef0a3c718d80a1779dab29efceaca701055d078d44c6` |
| `new_pet_insurance` | `8e442dc7bec24d7b3ebbb1876823353eeb11ab0c1dc175146ee40808905354a7` |
| `new_harbour_brunch` | `14b36d1c00aa5256af57daecdad7585602967a806424b9e5d2bce1d6593ca8ce` |
| `ambiguous_alice_form` | `063b848f0e18a37551c297f9fea04eb3878ee290412cca394480118f0e7a8c9a` |
| `ambiguous_renewal_april` | `0b7b258474b2663e9ec25e9ee429560f52ec0689d119106a0dc82b9ce71966fb` |
| `ambiguous_rehearsal_pickup` | `b094cb3a99b8a018d13bf9e769d72d4780a1b5aeb2ed647e7853419e09283da4` |
| `ambiguous_tax_documents` | `5ff64a2e64e8240fa182e471c1223201447bb3d9be8f0af35cb003eefd7f60f3` |
| `ambiguous_park_booking` | `6f359b87851e419d04c42124170d66105f3db147388da275c16a3101e4756ec8` |
| `ambiguous_cat_vaccine` | `06194dd11287587cb7c8f6dae26f0eae134163e6fa981db25cb9cbf9fcc6a256` |
| `ambiguous_wedding_payment` | `50b76e0d653b45c47a5a432797b33e93ab043e39db0f4038113053c95ab15451` |
| `ambiguous_guitar_lesson` | `cd6459c5e249bba0aab5abea5319b0f9e93bccec22dbdf8cf6dd7f00671ffd4f` |

## Spend estimate and accounting

Scripted serialized UTF-8 sizes at four bytes per token.

- Cap $4.000000
- Computed cost $0.654140

Twice the largest estimated trial per version in the requested matrix.

| Version | Mean USD per trial | Reservation USD per trial |
| --- | ---: | ---: |
| fix | 0.001366 | 0.003366 |
