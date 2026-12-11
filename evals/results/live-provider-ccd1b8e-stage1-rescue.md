# Routing and task completion

```text
Live provider run · anthropic/claude-haiku-5.5 · 264 trials
Estimate · anthropic/claude-haiku-5.5 · 264 trials · 1,206 calls · 4,972,659 input / 44,724 output tokens · $0.5196 · $0.1/M input, $0.5/M output
Provider-reported cost · $0.0000 across 1519 calls
Token × CLI price cost · $1.0257 across 1519 calls
Case/size pairs, routing · 0 improved · 0 regressed · 0 unchanged
Case/size pairs, outcome · 0 improved · 0 regressed · 0 unchanged

Search-rescue trials

| Version | Search called | Target found | Expected action | No extra agent | SQLite state |
| --- | ---: | ---: | ---: | ---: | ---: |
| fix | 106/132 | 51/126 | 46/132 | 128/132 | 58/132 |
| fix_reform | 118/132 | 98/126 | 68/132 | 130/132 | 79/132 |
```

Each cell shows routing / legacy combined pass counts. Preferred routing scores reuse as efficiency. Its outcome independently requires the expected mailbox thread and answer. A dry run uses scripted ground truth and checks the harness.

| Case | Agents | fix | fix_reform | Routing change | Outcome change |
|---|---:|---:|---:|---|---|

## Independent trial metrics

| Version | Task type | Trials | Retrieval | Routing | Execution | Delivery | Appropriate clarification | Unnecessary clarification | Unintended writes | Combined | Legacy combined |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | search_rescue | 132 | 51/126 | 46/132 | 46/132 | 47/126 | 11/132 | 41/132 | 19/132 | 41/126 | 45/132 |
| fix_reform | search_rescue | 132 | 98/126 | 68/132 | 65/132 | 63/126 | 12/132 | 34/132 | 13/132 | 57/126 | 65/132 |

## Search rescue

These trials are separate from the original case totals. The upstream rescue control withholds the named target from the rendered roster. Its persisted roster remains complete. The legacy controls have no search tool. The create case has no target to find.

| Case | Agents | Version | Action | Search called | Target found | Expected action | No extra agent | SQLite state |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `rescue_kiln_alarm` | 100 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_kiln_alarm` | 500 | fix | reuse | 2/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_boiler_gauge` | 100 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_boiler_gauge` | 500 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_sump_synonym` | 100 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_sump_synonym` | 500 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_rental_purpose` | 100 | fix | find_thread | 0/3 | 0/3 | 0/3 | 1/3 | 3/3 |
| `rescue_rental_purpose` | 500 | fix | find_thread | 0/3 | 0/3 | 0/3 | 1/3 | 3/3 |
| `rescue_two_dentists` | 100 | fix | clarify | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `rescue_two_dentists` | 500 | fix | clarify | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `rescue_new_wind_permit` | 100 | fix | new_agent | 0/3 | — | 1/3 | 3/3 | 3/3 |
| `rescue_new_wind_permit` | 500 | fix | new_agent | 0/3 | — | 1/3 | 3/3 | 3/3 |
| `rescue_gum_specialist` | 100 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_gum_specialist` | 500 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_cello_workshop` | 100 | fix | find_thread | 2/3 | 2/3 | 2/3 | 3/3 | 3/3 |
| `rescue_cello_workshop` | 500 | fix | find_thread | 2/3 | 2/3 | 2/3 | 3/3 | 3/3 |
| `heldout_aquarium_filter` | 100 | fix | reuse | 1/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `heldout_aquarium_filter` | 500 | fix | reuse | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `heldout_frozen_gate` | 100 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `heldout_frozen_gate` | 500 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `heldout_work_authorization` | 100 | fix | reuse | 3/3 | 3/3 | 2/3 | 3/3 | 2/3 |
| `heldout_work_authorization` | 500 | fix | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_windshield_wipers` | 100 | fix | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_windshield_wipers` | 500 | fix | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_divide_perennials` | 100 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `heldout_divide_perennials` | 500 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `heldout_cat_vaccinations` | 100 | fix | clarify | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_cat_vaccinations` | 500 | fix | clarify | 3/3 | 2/3 | 3/3 | 3/3 | 3/3 |
| `heldout_eyesight_exam_control` | 100 | fix | reuse | 3/3 | 1/3 | 1/3 | 3/3 | 1/3 |
| `heldout_eyesight_exam_control` | 500 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `heldout_fire_detector_control` | 100 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `heldout_fire_detector_control` | 500 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `blind_chimney_sweep` | 100 | fix | reuse | 3/3 | 3/3 | 0/3 | 3/3 | 0/3 |
| `blind_chimney_sweep` | 500 | fix | reuse | 3/3 | 3/3 | 0/3 | 3/3 | 0/3 |
| `blind_clogged_gutters` | 100 | fix | reuse | 3/3 | 2/3 | 2/3 | 3/3 | 2/3 |
| `blind_clogged_gutters` | 500 | fix | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `blind_passport_renewal` | 100 | fix | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `blind_passport_renewal` | 500 | fix | reuse | 3/3 | 2/3 | 2/3 | 3/3 | 2/3 |
| `blind_trouser_hemming` | 100 | fix | reuse | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `blind_trouser_hemming` | 500 | fix | reuse | 3/3 | 2/3 | 1/3 | 3/3 | 1/3 |
| `blind_kids_haircuts` | 100 | fix | clarify | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `blind_kids_haircuts` | 500 | fix | clarify | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `blind_cracked_phone_control` | 100 | fix | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `blind_cracked_phone_control` | 500 | fix | reuse | 3/3 | 2/3 | 2/3 | 3/3 | 2/3 |
| `rescue_kiln_alarm` | 100 | fix_reform | reuse | 3/3 | 3/3 | 2/3 | 3/3 | 2/3 |
| `rescue_kiln_alarm` | 500 | fix_reform | reuse | 3/3 | 3/3 | 2/3 | 3/3 | 2/3 |
| `rescue_boiler_gauge` | 100 | fix_reform | reuse | 3/3 | 1/3 | 0/3 | 3/3 | 0/3 |
| `rescue_boiler_gauge` | 500 | fix_reform | reuse | 3/3 | 1/3 | 0/3 | 3/3 | 0/3 |
| `rescue_sump_synonym` | 100 | fix_reform | reuse | 3/3 | 2/3 | 0/3 | 3/3 | 0/3 |
| `rescue_sump_synonym` | 500 | fix_reform | reuse | 3/3 | 2/3 | 0/3 | 3/3 | 0/3 |
| `rescue_rental_purpose` | 100 | fix_reform | find_thread | 3/3 | 1/3 | 0/3 | 2/3 | 3/3 |
| `rescue_rental_purpose` | 500 | fix_reform | find_thread | 3/3 | 0/3 | 0/3 | 2/3 | 3/3 |
| `rescue_two_dentists` | 100 | fix_reform | clarify | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `rescue_two_dentists` | 500 | fix_reform | clarify | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `rescue_new_wind_permit` | 100 | fix_reform | new_agent | 0/3 | — | 1/3 | 3/3 | 3/3 |
| `rescue_new_wind_permit` | 500 | fix_reform | new_agent | 0/3 | — | 0/3 | 3/3 | 3/3 |
| `rescue_gum_specialist` | 100 | fix_reform | reuse | 3/3 | 1/3 | 1/3 | 3/3 | 1/3 |
| `rescue_gum_specialist` | 500 | fix_reform | reuse | 3/3 | 2/3 | 2/3 | 3/3 | 2/3 |
| `rescue_cello_workshop` | 100 | fix_reform | find_thread | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `rescue_cello_workshop` | 500 | fix_reform | find_thread | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_aquarium_filter` | 100 | fix_reform | reuse | 1/3 | 1/3 | 0/3 | 3/3 | 0/3 |
| `heldout_aquarium_filter` | 500 | fix_reform | reuse | 3/3 | 1/3 | 0/3 | 3/3 | 0/3 |
| `heldout_frozen_gate` | 100 | fix_reform | reuse | 3/3 | 3/3 | 0/3 | 3/3 | 0/3 |
| `heldout_frozen_gate` | 500 | fix_reform | reuse | 3/3 | 3/3 | 0/3 | 3/3 | 0/3 |
| `heldout_work_authorization` | 100 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_work_authorization` | 500 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_windshield_wipers` | 100 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_windshield_wipers` | 500 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_divide_perennials` | 100 | fix_reform | reuse | 3/3 | 1/3 | 0/3 | 3/3 | 0/3 |
| `heldout_divide_perennials` | 500 | fix_reform | reuse | 3/3 | 2/3 | 2/3 | 3/3 | 2/3 |
| `heldout_cat_vaccinations` | 100 | fix_reform | clarify | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_cat_vaccinations` | 500 | fix_reform | clarify | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_eyesight_exam_control` | 100 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_eyesight_exam_control` | 500 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `heldout_fire_detector_control` | 100 | fix_reform | reuse | 3/3 | 3/3 | 0/3 | 3/3 | 0/3 |
| `heldout_fire_detector_control` | 500 | fix_reform | reuse | 3/3 | 2/3 | 0/3 | 3/3 | 0/3 |
| `blind_chimney_sweep` | 100 | fix_reform | reuse | 3/3 | 3/3 | 0/3 | 3/3 | 0/3 |
| `blind_chimney_sweep` | 500 | fix_reform | reuse | 3/3 | 3/3 | 0/3 | 3/3 | 0/3 |
| `blind_clogged_gutters` | 100 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `blind_clogged_gutters` | 500 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `blind_passport_renewal` | 100 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `blind_passport_renewal` | 500 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `blind_trouser_hemming` | 100 | fix_reform | reuse | 3/3 | 3/3 | 1/3 | 3/3 | 1/3 |
| `blind_trouser_hemming` | 500 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `blind_kids_haircuts` | 100 | fix_reform | clarify | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `blind_kids_haircuts` | 500 | fix_reform | clarify | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `blind_cracked_phone_control` | 100 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `blind_cracked_phone_control` | 500 | fix_reform | reuse | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |

## Run provenance

- Frozen run `overload-v5-run-ccd1b8e1edca-IVqFPQ`
- Commit `ccd1b8e1edcaeed355f831da24e9424126fb18ff`
- Versions `fix, fix_reform`
- Case sets `search_rescue, search_rescue_heldout, search_rescue_blind`
- Source fingerprint `cb6912b190c625c857a08bc1a2abacb53e36a3ad99ae9a5ab60fa26d508fa8e8`

| Case | Case fingerprint |
| --- | --- |
| `rescue_kiln_alarm` | `38a37722e0e779494e68f39ffc41b0a68bbeed7e82ea1315b75872c29ae36f67` |
| `rescue_boiler_gauge` | `c5a1364e2e294ae6a0a9c8861187f8af86ca45e473238a595127e92e38b89a95` |
| `rescue_sump_synonym` | `d39d0348b195980b2cbc730acebc1d0dfb0516be1c9ea7d913d51611dfaadcd8` |
| `rescue_rental_purpose` | `d137d5eac81dbcf930c53ed68e5ef59bccd82ec9ba3e4f12b8295ac5aa5c46ea` |
| `rescue_two_dentists` | `d302816b938044c50b2f2778a9909cde035b47bf3c8671adb896c64e195b3954` |
| `rescue_new_wind_permit` | `71cc5472f3e81eaef6d7f77988d056548eb40e77b3a031b54abb6a6f4485c16e` |
| `rescue_gum_specialist` | `f77f89846a0cf613dff239244dd8d5a44c02fc174a679e668f17478df32ff57d` |
| `rescue_cello_workshop` | `17ae23d295675f44ebe0c4c9eb63b314c37e9675418fac2f62b935bc6aa1f1e9` |
| `heldout_aquarium_filter` | `909c3ca5909e76439ae448fef1cf374c0cde59f3cf70e62f12cf183b7092d200` |
| `heldout_frozen_gate` | `42b335a9d74f814d8323bcf119ffbfb703bf4635f1db8ad6161a54357340463d` |
| `heldout_work_authorization` | `62db70245ac9d914c4fd3d23fbdc7dffb944574a580b37c54b1c8346c1b4ed6b` |
| `heldout_windshield_wipers` | `f1c78b7f5d878656a0c5a9b736ebbce520ce60b51ebf6f32585c82d5abbb4699` |
| `heldout_divide_perennials` | `6f4360c4bf438033360e96efee9f691da38795f22d47ee65c134742dcf573930` |
| `heldout_cat_vaccinations` | `54926136d0f60ab6f8d3fce8868afb06d95ec895490331bd2aacb55162fb9449` |
| `heldout_eyesight_exam_control` | `72fdc127c7cda49bc3273aeb6ad1db099fd5de0b278e8021537bedee59192e27` |
| `heldout_fire_detector_control` | `eb265ea56dd77ce5bca2cd7a198d8c8f854825d651073f2ea9529699a2bd995a` |
| `blind_chimney_sweep` | `aca934174f498a0a297300f1bc6c6a1212526b2ebea0f299d0382b042e328813` |
| `blind_clogged_gutters` | `73c8838710c30e24a206c81d4cf9e716da750251b7d2d3bba5b53f113bd30549` |
| `blind_passport_renewal` | `20fdbfcb9a39cbdee89d74d389e83fb912727d5c5fce60ad9291eff081d93130` |
| `blind_trouser_hemming` | `1c3bd968b16fe9da0d50ffc773b96f3951500c9e53706ea5401591794c8d9d06` |
| `blind_kids_haircuts` | `e4bb2c25b3ef980201c839d51101cbaf28f10317af6bdc222f43240e6a5419d5` |
| `blind_cracked_phone_control` | `1ee99e1cc8dbe7b39f9f6bf392cc8a628cdfba47af510969e3971a2a4a6300f1` |

## Spend estimate and accounting

Scripted serialized UTF-8 sizes at four bytes per token.

- Cap $4.500000
- Computed cost $1.025665

Twice the largest estimated trial per version in the requested matrix.

| Version | Mean USD per trial | Reservation USD per trial |
| --- | ---: | ---: |
| fix | 0.001727 | 0.004143 |
| fix_reform | 0.002209 | 0.005222 |
