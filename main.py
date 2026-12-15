#!/usr/bin/env python3
"""Minimum spanning tree total weight (exact), or -1 when disconnected."""
import gc
import os
from operator import itemgetter

# The solver builds only acyclic lists of ints and exits via os._exit,
# so cyclic garbage collection can never reclaim anything here; turning
# it off removes its container scans from the timed path.
gc.disable()

# Fast integer-list parsing: the input format is plain decimal integers
# separated by single spaces and LFs, so translating both separators to
# commas turns the file into a JSON array literal, which the standard
# library's C scanner parses into exact Python ints in one pass -- no
# intermediate token objects. A trailing dummy 0 absorbs the final comma
# and is popped. Any failure (unexpected bytes, scanner unavailable)
# falls back to the plain split-and-map parse. The guaranteed-ASCII
# input decodes as latin1, an identity byte mapping the scanner reads
# exactly like the ASCII text.
_TRANS = bytes.maketrans(b" \n", b",,")
try:
    import _json

    class _ScanCtx:
        object_hook = None
        object_pairs_hook = None
        parse_float = float
        parse_int = int
        parse_constant = int
        strict = True
        memo = {}

    _scan = _json.make_scanner(_ScanCtx())
except Exception:
    _scan = None


def _parse(data, m):
    if _scan is not None and data.endswith(b"\n"):
        try:
            nums = _scan((b"[" + data.translate(_TRANS) + b"0]").decode("latin1"), 0)[0]
            if len(nums) == 3 * m + 3:
                nums.pop()
                return nums
        except Exception:
            pass
    return list(map(int, data.split()))


def _dense(nums, n, m):
    """Kruskal for dense graphs (m >> n) without sorting every edge.

    Only a small fraction of the lightest edges can join the tree, so a
    weight threshold estimated from a strided sample of the weights
    keeps a few thousand candidate edges to sort and scan instead of
    the whole list. When those candidates leave several components --
    one vertex whose edges are all heavy is the classic case, forcing
    a plain Kruskal scan through nearly every sorted edge -- a second
    pass collects just the edges joining different components and
    scans them in weight order. Exactness is preserved: an edge inside
    a component can never join the tree, and every cross-component
    edge is still considered lightest first, exactly as a full Kruskal
    scan would. No cross-component edge at all means disconnected.
    """
    parent = [-1] * n
    need = n - 1

    def scan(order, nums=nums, parent=parent):
        gained = 0
        joined = 0
        for i in order:
            a = nums[i - 2]
            b = nums[i - 1]
            if a == b:
                continue  # a loop never joins the tree
            while parent[a] >= 0:
                a = parent[a]
            while parent[b] >= 0:
                b = parent[b]
            if a != b:
                if parent[a] > parent[b]:
                    a, b = b, a
                parent[a] += parent[b]
                parent[b] = a
                gained += nums[i]
                joined += 1
        return gained, joined

    # A 2048-point sample estimates the threshold quantile closely
    # enough; sorting a larger sample costs more than it saves.
    step = m // 2048 or 1
    sample = sorted(nums[4::3 * step])
    target = 6 * n
    if target > m // 4:
        target = m // 4
    pick = int(target / m * len(sample) * 1.3) + 10
    if pick >= len(sample):
        pick = len(sample) - 1
    limit = sample[pick]

    order = [i for i in range(4, 4 + 3 * m, 3) if nums[i] <= limit]
    order.sort(key=nums.__getitem__)
    total, taken = scan(order)

    while taken < need:
        roots = []
        for v in range(n):
            r = v
            while parent[r] >= 0:
                r = parent[r]
            roots.append(r)
        order = [
            i
            for i in range(4, 4 + 3 * m, 3)
            if nums[i] > limit and roots[nums[i - 2]] != roots[nums[i - 1]]
        ]
        if not order:
            return -1
        order.sort(key=nums.__getitem__)
        gained, joined = scan(order)
        total += gained
        taken += joined
        limit = -1  # any further round reconsiders every weight
    return total


def _finish(out_path, ans):
    with open(out_path, "wb") as f:
        f.write(b"%d\n" % ans)
    # Skip interpreter teardown; the answer is already flushed.
    os._exit(0)


def main():
    # Locate input/output: prefer the /input -> /output convention.
    try:
        name = os.listdir("/input")[0]
        stem = name.rsplit(".", 1)[0]
        in_path = "/input/" + name
        out_path = "/output/" + stem + ".out"
    except Exception:
        import sys

        in_path = sys.argv[1]
        out_path = sys.argv[2]

    with open(in_path, "rb") as f:
        data = f.read()

    # Peek at the header line first for the cheap early exits.
    nl = data.find(b"\n")
    head = data if nl < 0 else data[:nl]
    hp = head.split()
    n = int(hp[0])
    m = int(hp[1]) if len(hp) > 1 else 0

    if n == 1:
        _finish(out_path, 0)
    if m < n - 1:
        _finish(out_path, -1)

    nums = _parse(data, m)

    if m > 10 * n:
        _finish(out_path, _dense(nums, n, m))

    if m > 5 * n // 2:
        # A strided sample of the weights reveals two shapes where a
        # full sort wastes most of its work. Tiny weight ranges bucket
        # by weight with no sort at all; zero-heavy graphs union every
        # zero edge first (they need no ordering among themselves),
        # then only the edges joining the resulting components need
        # sorting. Both are exact Kruskal: every edge is considered
        # in nondecreasing weight order, and the completion pass
        # considers every cross-component edge.
        step = m // 512 or 1
        sample = nums[4::3 * step]
        ws = nums[4::3] if max(sample) <= 64 else None
        if ws is not None and max(ws) <= 64:
            us = nums[2::3]
            vs = nums[3::3]
            buckets = [[] for _ in range(max(ws) + 1)]
            for i, w in enumerate(ws):
                buckets[w].append(i)
            parent = [-1] * n
            total = 0
            taken = 0
            need = n - 1
            for w, edges in enumerate(buckets):
                for i in edges:
                    ru = us[i]
                    rv = vs[i]
                    if ru == rv:
                        continue
                    while parent[ru] >= 0:
                        ru = parent[ru]
                    while parent[rv] >= 0:
                        rv = parent[rv]
                    if ru != rv:
                        if parent[ru] > parent[rv]:
                            ru, rv = rv, ru
                        parent[ru] += parent[rv]
                        parent[rv] = ru
                        total += w
                        taken += 1
                        if taken == need:
                            break
                if taken == need:
                    break
            _finish(out_path, total if taken == need else -1)
        elif sample.count(0) * 5 >= len(sample) * 2:
            parent = [-1] * n
            taken = 0
            need = n - 1
            for i in [i for i in range(4, 4 + 3 * m, 3) if not nums[i]]:
                ru = nums[i - 2]
                rv = nums[i - 1]
                if ru == rv:
                    continue
                while parent[ru] >= 0:
                    ru = parent[ru]
                while parent[rv] >= 0:
                    rv = parent[rv]
                if ru != rv:
                    if parent[ru] > parent[rv]:
                        ru, rv = rv, ru
                    parent[ru] += parent[rv]
                    parent[rv] = ru
                    taken += 1
                    if taken == need:
                        break
            total = 0
            if taken < need:
                roots = []
                for v in range(n):
                    r = v
                    while parent[r] >= 0:
                        r = parent[r]
                    roots.append(r)
                order = [
                    i
                    for i in range(4, 4 + 3 * m, 3)
                    if nums[i] and roots[nums[i - 2]] != roots[nums[i - 1]]
                ]
                order.sort(key=nums.__getitem__)
                for i in order:
                    ru = nums[i - 2]
                    rv = nums[i - 1]
                    while parent[ru] >= 0:
                        ru = parent[ru]
                    while parent[rv] >= 0:
                        rv = parent[rv]
                    if ru != rv:
                        if parent[ru] > parent[rv]:
                            ru, rv = rv, ru
                        parent[ru] += parent[rv]
                        parent[rv] = ru
                        total += nums[i]
                        taken += 1
                        if taken == need:
                            break
            _finish(out_path, total if taken == need else -1)

    # Sparse graphs often hide an isolated vertex; a set scan finds it
    # far cheaper than running Kruskal to exhaustion on such inputs.
    if m < 3 * n and len(set(nums[2::3] + nums[3::3])) < n:
        _finish(out_path, -1)

    # Sort edge indices by weight, then materialise the three columns
    # in that order: itemgetter gathers each column in one C pass, and
    # scanning three sequential columns through zip beats chasing
    # strided indices back into the flat list for every edge.
    us = nums[2::3]
    vs = nums[3::3]
    ws = nums[4::3]
    order = sorted(range(m), key=ws.__getitem__)
    # A one-index itemgetter returns a scalar, not a tuple, so the
    # single-edge case keeps the columns as they are.
    if m == 1:
        sus, svs, sws = us, vs, ws
    else:
        pick = itemgetter(*order)
        sus = pick(us)
        svs = pick(vs)
        sws = pick(ws)

    # Union-find; parent[root] stores the negative component size.
    parent = [-1] * n
    total = 0
    taken = 0
    need = n - 1
    for ru, rv, w in zip(sus, svs, sws):
        if ru == rv:
            continue  # a loop never joins the tree; skip both finds
        while parent[ru] >= 0:
            ru = parent[ru]
        while parent[rv] >= 0:
            rv = parent[rv]
        if ru != rv:
            # union by size (more negative = larger component)
            if parent[ru] > parent[rv]:
                ru, rv = rv, ru
            parent[ru] += parent[rv]
            parent[rv] = ru
            total += w
            taken += 1
            if taken == need:
                break

    _finish(out_path, total if taken == need else -1)


if __name__ == "__main__":
    main()
