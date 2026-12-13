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
            nums = _scan((b"[" + data.translate(_TRANS) + b"0]").decode(), 0)[0]
            if len(nums) == 3 * m + 3:
                nums.pop()
                return nums
        except Exception:
            pass
    return list(map(int, data.split()))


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
