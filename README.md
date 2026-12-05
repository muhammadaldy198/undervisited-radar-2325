# Undervisited Radar

Ranks eligible games (under 25,000 visits) from a JSON snapshot by their
likelihood of breaking out, writing the ranked game ids as JSON. It uses a
deterministic ridge-margin model over visit, favorite, session, age, and
daily-traffic trend features, with the number of picks capped by overall
platform drift. Standard library only; run `python3 main.py <input> <output>`.

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=badge&utm_medium=readme)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/muhammadaldy198/undervisited-radar-2325/rank.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/muhammadaldy198/undervisited-radar-2325/reward.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
