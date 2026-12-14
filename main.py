#!/usr/bin/env python3
"""Minimum spanning tree total weight (exact), or -1 when disconnected."""
import os

# Fast integer-list parsing: the input format is plain decimal integers
# separated by single spaces and LFs, so translating both separators to
# commas turns the file into a JSON array literal, which the standard
# library's C scanner parses into exact Python ints in one pass -- no
# intermediate token objects. A trailing dummy 0 absorbs the final comma
# and is popped. Any failure (unexpected bytes, scanner unavailable)
# falls back to the plain split-and-map parse.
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
            nums = _scan((b"[" + data.translate(_TRANS) + b"0]").decode("ascii"), 0)[0]
            if len(nums) == 3 * m + 3:
                nums.pop()
                return nums
        except Exception:
            pass
    return list(map(int, data.split()))


def _dense(nums, n, m):
    """Kruskal for dense graphs (m >> n) without sorting every edge.

    The tree is decided by a small fraction of the lightest edges, so a
    weight threshold estimated from a strided sample of the weights
    keeps only a few thousand candidate edges to sort and scan. If that
    leaves several components -- for example one vertex whose edges are
    all heavy, which forces a plain Kruskal scan through nearly the
    whole sorted list -- a second pass collects only the edges joining
    different components and finishes Kruskal on them in weight order.
    That is exact: an edge inside a component can never join the tree,
    and every cross-component edge is considered, lightest first, so
    the result equals a full Kruskal scan. Returns -1 when the graph is
    disconnected (no cross-component edge remains).
    """
    parent = [-1] * n
    total = 0
    taken = 0
    need = n - 1

    step = m // 4096 or 1
    sample = sorted(nums[4::3 * step])
    target = 6 * n
    if target > m // 4:
        target = m // 4
    idx = int(target / m * len(sample) * 1.3) + 10
    if idx >= len(sample):
        idx = len(sample) - 1
    thresh = sample[idx]

    order = [i for i in range(4, 4 + 3 * m, 3) if nums[i] <= thresh]
    order.sort(key=nums.__getitem__)

    while True:
        for i in order:
            ru = nums[i - 2]
            rv = nums[i - 1]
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
                total += nums[i]
                taken += 1
                if taken == need:
                    return total
        # Candidate edges exhausted with components left: collect the
        # heavier edges that join different components and scan those.
        roots = []
        for v in range(n):
            r = v
            while parent[r] >= 0:
                r = parent[r]
            roots.append(r)
        order = [
            i
            for i in range(4, 4 + 3 * m, 3)
            if nums[i] > thresh and roots[nums[i - 2]] != roots[nums[i - 1]]
        ]
        if not order:
            return -1
        order.sort(key=nums.__getitem__)
        thresh = -1  # next round, if any, reconsiders every weight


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
        with open(out_path, "wb") as f:
            f.write(b"0\n")
        os._exit(0)
    if m < n - 1:
        with open(out_path, "wb") as f:
            f.write(b"-1\n")
        os._exit(0)

    nums = _parse(data, m)

    # Sparse graphs often hide an isolated vertex; a set scan finds it
    # far cheaper than running Kruskal to exhaustion on such inputs.
    if m < 3 * n and len(set(nums[2::3] + nums[3::3])) < n:
        with open(out_path, "wb") as f:
            f.write(b"-1\n")
        os._exit(0)

    if m > 10 * n:
        ans = _dense(nums, n, m)
        with open(out_path, "wb") as f:
            f.write(b"%d\n" % ans)
        os._exit(0)

    # Sort the positions of the weights inside the flat list; each edge
    # is then nums[i-2], nums[i-1], nums[i] with no column copies.
    order = sorted(range(4, 4 + 3 * m, 3), key=nums.__getitem__)

    # Union-find; parent[root] stores the negative component size.
    parent = [-1] * n
    total = 0
    taken = 0
    need = n - 1
    for i in order:
        ru = nums[i - 2]
        rv = nums[i - 1]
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
            total += nums[i]
            taken += 1
            if taken == need:
                break

    ans = total if taken == need else -1
    with open(out_path, "wb") as f:
        f.write(b"%d\n" % ans)
    # Skip interpreter teardown; the answer is already flushed.
    os._exit(0)


if __name__ == "__main__":
    main()
