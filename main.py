#!/usr/bin/env python3
"""Minimum spanning tree total weight (exact), or -1 when disconnected."""
import os
import sys
from heapq import heapify, heappop


def main():
    # Locate input/output: prefer the /input -> /output convention.
    try:
        name = os.listdir("/input")[0]
        stem = name.rsplit(".", 1)[0]
        in_path = "/input/" + name
        out_path = "/output/" + stem + ".out"
    except Exception:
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

    # Full parse: flat ints, then strided slices for u / v / w columns.
    nums = list(map(int, data.split()))
    us = nums[2::3]
    vs = nums[3::3]
    ws = nums[4::3]

    # Sparse graphs often hide an isolated vertex; a set scan finds it
    # far cheaper than running Kruskal to exhaustion on such inputs.
    if m < 4 * n:
        seen = set(us)
        seen.update(vs)
        if len(seen) < n:
            with open(out_path, "wb") as f:
                f.write(b"-1\n")
            os._exit(0)

    # Union-find; parent[root] stores the negative component size.
    parent = [-1] * n
    total = 0
    taken = 0
    need = n - 1

    if m > 10 * n:
        # Dense: pack each edge into one int (w high, then u, then v)
        # and pop in ascending weight order from a heap.
        edges = [(w << 32) | (u << 16) | v for u, v, w in zip(us, vs, ws)]
        heapify(edges)
        while taken < need and edges:
            e = heappop(edges)
            ru = e >> 16 & 65535
            rv = e & 65535
            # find with path halving, inline for speed
            x = ru
            while parent[x] >= 0:
                p = parent[x]
                if parent[p] >= 0:
                    parent[x] = parent[p]
                x = p
            ru = x
            x = rv
            while parent[x] >= 0:
                p = parent[x]
                if parent[p] >= 0:
                    parent[x] = parent[p]
                x = p
            rv = x
            if ru != rv:
                # union by size (more negative = larger component)
                if parent[ru] > parent[rv]:
                    ru, rv = rv, ru
                parent[ru] += parent[rv]
                parent[rv] = ru
                total += e >> 32
                taken += 1
    else:
        # Sparse/medium: sort edge indices by weight once, then scan.
        order = sorted(range(m), key=ws.__getitem__)
        for i in order:
            ru = us[i]
            rv = vs[i]
            x = ru
            while parent[x] >= 0:
                p = parent[x]
                if parent[p] >= 0:
                    parent[x] = parent[p]
                x = p
            ru = x
            x = rv
            while parent[x] >= 0:
                p = parent[x]
                if parent[p] >= 0:
                    parent[x] = parent[p]
                x = p
            rv = x
            if ru != rv:
                if parent[ru] > parent[rv]:
                    ru, rv = rv, ru
                parent[ru] += parent[rv]
                parent[rv] = ru
                total += ws[i]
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
