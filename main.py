#!/usr/bin/env python3
"""Exact 0/1 knapsack solver (Python 3.13, standard library only).

Reads a batch of cases from /input/<id>.in (the only file in /input) and
writes one answer line per case to /output/<id>.out.  When /input holds no
file (local development only) it reads stdin and writes stdout instead.

Per case the solver picks the cheapest exact method for the case's shape:
  * all usable items fit            -> their total value
  * DP over capacities (n * W small), list-comprehension or plain loops
    depending on the average number of cells updated per item
  * DP over values     (n * sumV small)
  * meet in the middle (n <= 30)
  * Pareto-frontier DP (safety net for any other shape)
Items heavier than W and zero-value items are dropped up front (they can
never improve the answer).  Nothing else is pruned: in 0/1 knapsack an
item "dominated" by another single item can still be taken together
with it, so dropping it would change the optimum.
"""

import os
from bisect import bisect_right

INF = 1 << 62
# Below this many updated cells per item, plain reverse loops beat the
# list-comprehension form (measured crossover on CPython 3.12).
LOOPS_MAX_CELLS = 450


def dp_weight(items, W, mean_w):
    """Max value with capacity W.  dp[c] = best value using capacity <= c.

    Only capacities up to the total weight processed so far can hold a
    non-zero value, so the updated window grows with the items.  Before
    each item the not-yet-written stretch (cur, lim] is filled with the
    carried best value dp[cur] -- every processed item fits in cur, so
    that is the correct "<= c" value there.  The fill intervals are
    disjoint, so the fills cost O(W) over the whole run.
    """
    if W + 1 - mean_w <= LOOPS_MAX_CELLS:
        dp = [0] * (W + 1)
        cur = 0
        n = len(items)
        i = 0
        # Phase 1: the window grows until it spans W (only a few items).
        while i < n and cur < W:
            w, v = items[i]
            i += 1
            lim = cur + w
            if lim > W:
                lim = W
            if lim > cur:
                dp[cur + 1:lim + 1] = [dp[cur]] * (lim - cur)
            for c in range(lim, w - 1, -1):
                nv = dp[c - w] + v
                if nv > dp[c]:
                    dp[c] = nv
            cur = lim
        # Phase 2: steady state -- tight loop, no window bookkeeping.
        while i < n:
            w, v = items[i]
            i += 1
            for c in range(W, w - 1, -1):
                nv = dp[c - w] + v
                if nv > dp[c]:
                    dp[c] = nv
        return dp[cur]
    dp = [0] * (W + 1)
    cur = 0
    for w, v in items:
        lim = cur + w
        if lim > W:
            lim = W
        if lim > cur:
            dp[cur + 1:lim + 1] = [dp[cur]] * (lim - cur)
        # One shifted list plus one max pass per item; the right-hand side
        # is built from the previous dp only, so each item is used at most
        # once (0/1 semantics).
        sh = [x + v for x in dp[:lim - w + 1]]
        dp[w:lim + 1] = [a if a >= b else b
                         for a, b in zip(dp[w:lim + 1], sh)]
        cur = lim
    return dp[cur]


def dp_value(items, tot_v, W):
    """Min weight achieving each value.  dp[x] = least weight for value x.

    Same growing window: only values up to the total value processed so
    far are reachable.
    """
    dp = [INF] * (tot_v + 1)
    dp[0] = 0
    cur = 0
    for w, v in items:
        lim = cur + v
        sh = [x + w for x in dp[:cur + 1]]
        dp[v:lim + 1] = [a if a <= b else b for a, b in zip(dp[v:lim + 1], sh)]
        cur = lim
    for val in range(tot_v, -1, -1):
        if dp[val] <= W:
            return val
    return 0


def _subsets(half, W):
    """All (weight, value) subset sums of half, pruned to weight <= W."""
    subs = [(0, 0)]
    for w, v in half:
        subs += [(a + w, b + v) for a, b in subs if a + w <= W]
    return subs


def meet_in_middle(items, W):
    """Exact meet in the middle for n <= 30."""
    h = len(items) // 2
    left = _subsets(items[:h], W)
    right = _subsets(items[h:], W)
    right.sort()
    rw = []
    rv = []
    best = -1
    for w, v in right:
        if v > best:
            best = v
            rw.append(w)
            rv.append(v)
    ans = 0
    for w, v in left:
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            t = v + rv[i]
            if t > ans:
                ans = t
    return ans


def frontier(items, W):
    """Pareto-frontier DP: keep only (weight, value) pairs no other beats."""
    pairs = [(0, 0)]
    for w, v in items:
        new = [(a + w, b + v) for a, b in pairs if a + w <= W]
        merged = sorted(pairs + new)
        pruned = []
        best = -1
        for a, b in merged:
            if b > best:
                best = b
                pruned.append((a, b))
        pairs = pruned
    return pairs[-1][1] if pairs else 0


def solve_case(items, W, tot_w, tot_v):
    """items: list of (weight, value) with 1 <= weight <= W, value > 0."""
    n = len(items)
    if n == 0 or W == 0:
        return 0
    if tot_w <= W:
        return tot_v
    if n == 1:
        return items[0][1]

    cost_w = n * (W + 1)
    cost_v = n * (tot_v + 1)
    if n <= 30:
        # Meet in the middle costs ~2**(n/2) subset enumerations.
        if (1 << (n // 2 + 1)) < cost_w and (1 << (n // 2 + 1)) < cost_v:
            return meet_in_middle(items, W)
    if cost_w <= cost_v:
        if cost_w <= 4_000_000:
            return dp_weight(items, W, tot_w // n)
    elif cost_v <= 4_000_000:
        return dp_value(items, tot_v, W)
    # No cheap DP: fall back to the frontier method (exact for any shape).
    return frontier(items, W)


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    t = nums[0]
    idx = 1
    out = []
    append = out.append
    for _ in range(t):
        n = nums[idx]
        W = nums[idx + 1]
        idx += 2
        if n == 0:
            append("0")
            continue
        items = []
        iadd = items.append
        tot_w = 0
        tot_v = 0
        for _ in range(n):
            w = nums[idx]
            v = nums[idx + 1]
            idx += 2
            if w <= W and v > 0:
                iadd((w, v))
                tot_w += w
                tot_v += v
        if not items:
            append("0")
        else:
            append(str(solve_case(items, W, tot_w, tot_v)))
    return "\n".join(out) + ("\n" if out else "")


def main():
    in_path = None
    if os.path.isdir("/input"):
        for name in sorted(os.listdir("/input")):
            if name.endswith(".in"):
                in_path = os.path.join("/input", name)
                break
    if in_path is None:
        # Local development fallback: stdin -> stdout.
        import sys
        sys.stdout.write(solve(sys.stdin.buffer.read()))
        return
    with open(in_path, "rb") as f:
        result = solve(f.read())
    stem = os.path.splitext(os.path.basename(in_path))[0]
    os.makedirs("/output", exist_ok=True)
    with open(os.path.join("/output", stem + ".out"), "w") as f:
        f.write(result)


if __name__ == "__main__":
    main()
