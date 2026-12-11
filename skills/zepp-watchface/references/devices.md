# Round Amazfit watches (Zepp OS)

From the official device list (https://docs.zepp.com/docs/reference/related-resources/device-list/,
read 2026-12-11). Only **round** screens are supported by the generator; square and band models
are listed at the end for reference.

Use the values with `scripts/new_watchface.py`:
`--screen <W> --preview <P> --device "<name>" --target <short-name>` (the target name is free,
e.g. `balance3`; it becomes `assets/<target>.r/`). One `.zab` built for a round `designWidth`
also contains packages scaled for the other round sizes, but always check the previews at the
real size of the watch you care about (`DIAMETER_MM` in the config for `real_size.png`).

| Device | Screen (W = H) | Preview | API_LEVEL / Zepp OS |
| --- | --- | --- | --- |
| Amazfit Balance 3 | 480 | 324 | 4.4 / 5.0 |
| Amazfit Balance Ultra | 480 | 324 | 4.4 / 5.0 |
| Amazfit Cheetah 2 Ultra | 480 | 324 | 4.3 / 5.0 |
| Amazfit Cheetah 2 Pro | 466 | 314 | 4.3 / 5.0 |
| Amazfit Active 3 Premium | 466 | 314 | 4.2 / 5.0 |
| Amazfit T-Rex Ultra 2 | 480 | 324 | 4.2 / 5.0 |
| Amazfit Active Max | 480 | 324 | 4.2 / 5.0 |
| Amazfit T-Rex 3 Pro (44 mm) | 466 | 314 | 4.2 / 5.0 |
| Amazfit T-Rex 3 Pro (48 mm) | 480 | 324 | 4.2 / 5.0 |
| Amazfit Balance 2 | 480 | 324 | 4.2 / 5.0 |
| **Amazfit Active 2 (Round)** — default | 466 | 314 | 4.2 / 5.0 |
| Amazfit T-Rex 3 | 480 | 324 | 4.0 / 4.5 |
| Amazfit Active Edge | 360 | 243 | 3.5 / 3.5 |
| Amazfit Balance | 480 | 324 | 3.7 / 4.0 |
| Amazfit Cheetah Pro | 480 | 324 | 3.6 / 3.5 |
| Amazfit Cheetah (Round) | 454 | 306 | 3.6 / 3.5 |
| Amazfit T-Rex Ultra | 454 | 306 | 3.6 / 3.5 |
| Amazfit GTR 4 | 466 | 314 | 3.6 / 3.5 |
| Amazfit Falcon | 416 | 280 | 3.6 / 3.5 |
| Amazfit GTR Mini | 416 | 280 | 2.0 / 2.0 |
| Amazfit T-Rex 2 | 454 | 306 | 2.1 / 2.1 |
| Amazfit GTR 3 Pro | 480 | 324 | – / 1.0 |
| Amazfit GTR 3 | 454 | 306 | – / 1.0 |

The templates use the module API (`@zos/ui`), available from API_LEVEL 2.0, and `app.json`
declares `minVersion: "2.0"`. The GTR 3 family (Zepp OS 1.0, no API_LEVEL) needs the old `hmUI`
style and is **not** covered. Models with API_LEVEL 2.x (GTR Mini, T-Rex 2) are covered in
principle but untested: try them on the simulator first.

The Active 2 Round display is 1.32" ≈ 33.5 mm (the generator default `DIAMETER_MM`). For other
models look up the diameter on the product page.

## Not supported (non-round)

Active 2 (Square), Bip 6, Active, Cheetah (Square), GTS 4, GTS 3: 390 × 450 · Bip Max: 432 × 514 ·
Bip 5 / Bip 5 Unity: 320 × 380 · GTS 4 mini: 336 × 384 · Band 7: 194 × 368.
