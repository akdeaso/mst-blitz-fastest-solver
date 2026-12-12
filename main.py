import os
import sys


def main():
    try:
        name = os.listdir("/input")[0]
        in_path = "/input/" + name
        out_path = "/output/" + name.rsplit(".", 1)[0] + ".out"
    except Exception:
        in_path = sys.argv[1]
        out_path = sys.argv[2]

    with open(in_path, "rb") as f:
        data = f.read()

    # Header first: trivial cases never need the full parse.
    head = data.split(b"\n", 1)[0].split()
    n = int(head[0])
    m = int(head[1])
    if n == 1:
        with open(out_path, "wb") as f:
            f.write(b"0\n")
        os._exit(0)
    if m < n - 1:
        with open(out_path, "wb") as f:
            f.write(b"-1\n")
        os._exit(0)

    nums = list(map(int, data.split()))
    us = nums[2::3]
    vs = nums[3::3]
    ws = nums[4::3]

    # A vertex touched by no edge makes the graph disconnected;
    # detecting it with C-speed set building skips the sort entirely.
    # Only pay for the set when the graph is sparse enough that an
    # isolated vertex is plausible: with m >= 4n the Kruskal scan
    # below still returns -1 correctly, and connected dense cases
    # (the common shape at that ratio) skip 2m set insertions.
    if m < 4 * n:
        seen = set(us)
        seen.update(vs)
        if len(seen) < n:
            with open(out_path, "wb") as f:
                f.write(b"-1\n")
            os._exit(0)

    # parent[x] < 0 at a root, holding the negated component size;
    # otherwise parent[x] is the next vertex towards the root.
    parent = [-1] * n
    total = 0
    taken = 0
    need = n - 1

    if m > 10 * n:
        # Dense graph: only the lightest few edges can matter, so a heap
        # beats sorting every edge.  Pack (w, u, v) into one integer;
        # u and v are below 2**16 because n <= 50000.
        from heapq import heapify, heappop

        edges = [(w << 32) | (u << 16) | v for u, v, w in zip(us, vs, ws)]
        heapify(edges)
        while edges:
            e = heappop(edges)
            ru = e >> 16 & 65535
            rv = e & 65535
            while parent[ru] >= 0:
                p = parent[ru]
                gp = parent[p]
                if gp >= 0:
                    parent[ru] = gp
                    ru = gp
                else:
                    ru = p
            while parent[rv] >= 0:
                p = parent[rv]
                gp = parent[p]
                if gp >= 0:
                    parent[rv] = gp
                    rv = gp
                else:
                    rv = p
            if ru != rv:
                if parent[ru] > parent[rv]:
                    ru, rv = rv, ru
                parent[ru] += parent[rv]
                parent[rv] = ru
                total += e >> 32
                taken += 1
                if taken == need:
                    break
    else:
        # Sort edge indices by weight; the key function is a C-level
        # list lookup, so no tuples or packed integers are built.
        order = sorted(range(m), key=ws.__getitem__)
        for i in order:
            ru = us[i]
            rv = vs[i]
            while parent[ru] >= 0:
                p = parent[ru]
                gp = parent[p]
                if gp >= 0:
                    parent[ru] = gp
                    ru = gp
                else:
                    ru = p
            while parent[rv] >= 0:
                p = parent[rv]
                gp = parent[p]
                if gp >= 0:
                    parent[rv] = gp
                    rv = gp
                else:
                    rv = p
            if ru != rv:
                if parent[ru] > parent[rv]:
                    ru, rv = rv, ru
                parent[ru] += parent[rv]
                parent[rv] = ru
                total += ws[i]
                taken += 1
                if taken == need:
                    break

    answer = total if taken == need else -1
    with open(out_path, "wb") as f:
        f.write(b"%d\n" % answer)
    # Output is closed and flushed; skip freeing every parsed int.
    os._exit(0)


main()
