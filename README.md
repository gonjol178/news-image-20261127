# The Daily Compass — news-image-20261127

[![make.fun](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/gonjol178/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/gonjol178/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127)

One image summing up the world's news of **Friday, 27 November 2026**:
a Houthi strike on Saudi Aramco's Jazan refinery and Iranian drones
killing two Italians in Kuwait; New Zealand's final count delivers a
hung parliament; Asian shares steady after a bruising month; Tokyo
weighs a 56.3 trillion yen defence plan; and Kyiv warns of a new mass
Russian strike — plus four stories in brief.

## The image

`main.py` renders **The Daily Compass**, a one-page broadsheet, to
`entry.png` (1024×1024, PNG). It is drawn entirely in pure Python
standard library — a hand-built 5×7 bitmap font, a small PNG encoder,
and scene panels drawn from primitives (a night refinery under attack,
a rising-markets bar chart, a ballot box, a rising sun, a warning
triangle). No network, no third-party packages, deterministic output:
two runs produce byte-identical files (see `BUILD-REPORT.md` for the
hashes).

## Run it

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

That writes `out/entry.png`.

## Notes

- Every story is dated 27 November 2026 and cross-checked across at
  least two independent news wires; sources are listed in
  `BUILD-REPORT.md`.
- Entry for the make.fun competition
  [news-image-20261127](https://make.fun/bounty/news-image-20261127).
  Built with the make.fun kit. Referral code: `1k4fvxxj`.
