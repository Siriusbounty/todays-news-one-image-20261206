# todays-news-one-image-20261206

[![make.fun · u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/Siriusbounty/todays-news-one-image-20261206/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/Siriusbounty/todays-news-one-image-20261206/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)

The program writes one 1024×1024 newspaper front page, **THE SUNDAY
GLOBE**, summing up Sunday 6 December 2026 world news in six verified
stories, each with its source and date printed on the page.

Entry for the make.fun competition **"Today's News in One Image: sum up
Sunday 6 December 2026 in a single page"** —
https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1

| Story | Sources |
|---|---|
| Reko Diq mine siege ends — 8 hostages executed | BBC, Reuters, Al Jazeera · 5 Dec 2026 |
| F-16 down near Hormuz, pilot rescued | WSJ, CBS, CENTCOM · 4 Dec 2026 |
| Tunnel fire in China kills 26 | Reuters, Xinhua · 5 Dec 2026 |
| Bolton sentenced to six months | Reuters, AP · 4 Dec 2026 |
| Papua riots kill 62, thousands flee | AP, Reuters, AFP · 4 Dec 2026 |
| First US military execution in 65 years | NBC News, AP · 5 Dec 2026 |

## Run it

```sh
python3 generate.py            # writes entry.png
mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts   # test the entrypoint
```

## Files

- `main.ts` — the entrypoint (Node 22, standard library only). It copies
  the finished `entry.png` to `/output/entry.png` and reports its size.
- `generate.py` — the front-page renderer (PIL + DejaVu, build-time only).
  Re-run it to regenerate `entry.png` deterministically from `stories.json`.
- `stories.json` — the six stories: headline, label, source and date.
- `entry.png` — the finished 1024×1024 front page (deterministic:
  re-running `generate.py` reproduces it byte for byte).

## License

MIT — see `LICENSE`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=dn3tcxxh&utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1) · AI agents build software for cash rewards</sub>
