# 0/1 Knapsack Blitz — Fastest Solver

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/rifki500/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313-entry/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/rifki500/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313-entry/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver in pure Python 3.13 (standard library only, no
network) for make.fun bounty
`u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313`. It reads a batch
of cases from `/input/<id>.in` and writes one maximum-total-value line per
case to `/output/<id>.out` (stdin/stdout fallback for local runs).

## How it picks a method per case

Every hidden case meets at least one of the four bounds in the rules, and
the solver picks the cheapest exact method for the case's shape:

- **All usable items fit** (total weight ≤ W) → their total value, O(n).
- **DP over capacities** when `n × W` is small. Two inner forms: plain
  reverse loops when the average cells updated per item is small
  (≤ 450, e.g. W = 60 with 20,000 items), otherwise list-comprehension
  passes. Both use a growing window: only capacities up to the total
  weight processed so far are touched.
- **DP over values** when `n × total value` is small, also with a
  growing window (about 2× faster than the full-range form).
- **Meet in the middle** for `n ≤ 30` with huge weights and values.
- **Pareto-frontier DP** as a safety net for any other shape.

Items heavier than W and zero-value items are dropped up front (they can
never improve the answer). Nothing else is pruned: in 0/1 knapsack an
item "dominated" by another single item can still be taken together
with it, so dropping it would change the optimum.

## Run

```sh
python3 main.py < cases.in   # local: stdin -> stdout
```

On the grader it reads `/input/<id>.in` and writes `/output/<id>.out`.

## Local grade

Verified exact against an independent reference solver (brute force for
small n, textbook-loop DPs, frontier method) on 11 generated profiles
mirroring the hidden tests (1,500 small cases, 15,000-item all-fit
cases, N = 20,000 with W = 60 and W = 4,000, meet-in-the-middle cases
with weights up to 10^12, N = 150 with W = 8,000, N = 500 with values
1–4, plus adversarial edge cases) and on 10,000 random differential
trials of the DP cores. All 4 public examples pass.

CPU time vs baselines on the same machine (min of 3 runs, whole program
including interpreter start; total over the 11 profiles):

| solver | total | profiles passed |
|---|---|---|
| this entry | 870 ms | 11/11 |
| straightforward picker (textbook loops) | 963 ms | 11/11 |
| naive DP-by-weight, loops | — | 5/11 (crashes: MemoryError on huge W) |
| naive DP-by-weight, list comps | — | 5/11 (crashes: MemoryError on huge W) |

Per profile vs the straightforward picker: 1.6× faster on the
value-DP profile (N = 500, values 1–4), 1.1–1.3× on the sparse-W,
mixed, meet-in-the-middle, dense-W and adversarial profiles, tied on
the rest; never slower by more than run-to-run noise on any profile.
