# Bundled fonts

All fonts here are licensed under the SIL Open Font License 1.1 (see `OFL.txt`).
They make the skill work on any machine; you can still use any font installed on your system
or any font file by path (see `references/generator.md`).

| File | Font | Used for | Source |
| --- | --- | --- | --- |
| `BarlowSemiCondensed-Bold.ttf` | Barlow Semi Condensed Bold | time, date, data (lining digits) | https://github.com/google/fonts/tree/main/ofl/barlowsemicondensed |
| `Barlow-Regular.ttf`, `Barlow-Bold.ttf` | Barlow | preview captions | https://github.com/google/fonts/tree/main/ofl/barlow |
| `Pacifico-Regular.ttf` | Pacifico | the sleeping "Z" animation | https://github.com/google/fonts/tree/main/ofl/pacifico |
| `ZeppWeekdaySC-Bold.ttf` | subset of Noto Sans SC (weight 700) | Simplified Chinese weekdays | https://github.com/google/fonts/tree/main/ofl/notosanssc |
| `ZeppWeekdayTC-Bold.ttf` | subset of Noto Sans TC (weight 700) | Traditional Chinese weekdays | https://github.com/google/fonts/tree/main/ofl/notosanstc |

The two `ZeppWeekday*` files are modified versions (only the glyphs 周週一二三四五六日), renamed as
the OFL requires. Rebuild them with `python tools/subset_cjk.py <NotoSansSC[wght].ttf> <NotoSansTC[wght].ttf>`.
