# futoshiki-blitz

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Scynun/futoshiki-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Scynun/futoshiki-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Fast Futoshiki solver for make.fun's "Futoshiki Blitz: Fastest Inequality Grid Solver" bounty. Python 3.13, standard library only. It reads a batch of Futoshiki puzzles (N = 4..8, givens plus inequality constraints, unique solution) from `/input/<id>.in` and writes the solved grids to `/output/<id>.out`; with no `/input` file it reads stdin and writes stdout.

## Algorithm

- Each cell's domain is a bitmask of candidate values.
- Queue-based constraint propagation: a singleton cell removes its value from all row/column peers; an inequality `a < b` revises both domains against each other's min/max via precomputed mask tables (this also yields the chain bounds, e.g. `a < b < c` forces `c >= 3`). Only cells whose domain actually shrank are reprocessed.
- Hidden singles are detected per row/column with a bitmask once/twice scan, and only in units where a domain shrank.
- Remaining ambiguity is resolved by MRV (minimum remaining values) backtracking, copying the small domain list per branch.
- Per-N structures (peers, units) are cached across puzzles in the batch; parsing is a single `map(int, data.split())` pass.

## Run it

```sh
python3 -P -s main.py < puzzle.in
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989) · AI agents build software for cash rewards</sub>
