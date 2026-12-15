#!/usr/bin/env python3
"""Exact minimum-spanning-tree weight, or -1 for a disconnected graph."""
import gc
import os
from operator import itemgetter

# Nothing cyclic is ever allocated here -- only flat lists of ints --
# and the process leaves through os._exit, so cyclic collection would
# be pure overhead on the clock. Switch it off up front.
gc.disable()

# Input is decimal integers separated by single spaces and newlines.
# Mapping both separators to commas yields a JSON array literal, which
# the C scanner in _json turns into exact ints in a single pass, with
# no token objects in between. A dummy trailing zero soaks up the last
# comma and is removed afterwards. Latin-1 decoding is the identity on
# bytes, and the input is guaranteed ASCII, so the scanner sees the
# same text. Any surprise falls back to splitting and mapping int().
_TO_COMMAS = bytes.maketrans(b" \n", b",,")
try:
    import _json

    class _ScannerContext:
        object_hook = None
        object_pairs_hook = None
        parse_float = float
        parse_int = int
        parse_constant = int
        strict = True
        memo = {}

    _scan_json = _json.make_scanner(_ScannerContext())
except Exception:
    _scan_json = None


def _read_ints(raw, edge_count):
    if _scan_json is not None and raw.endswith(b"\n"):
        try:
            values = _scan_json(
                (b"[" + raw.translate(_TO_COMMAS) + b"0]").decode("latin1"), 0
            )[0]
            if len(values) == 3 * edge_count + 3:
                values.pop()
                return values
        except Exception:
            pass
    return list(map(int, raw.split()))


def _emit(path, answer):
    with open(path, "wb") as handle:
        handle.write(b"%d\n" % answer)
    # The answer is flushed; skip interpreter shutdown work.
    os._exit(0)


def _join_scan(columns, comp, want):
    """Run Kruskal over (tail, head, weight) triples in weight order.

    comp[root] holds the negated component size. Returns the weight
    gained and how many edges joined the forest.
    """
    gained = 0
    joined = 0
    for a, b, w in columns:
        if a == b:
            continue
        while comp[a] >= 0:
            a = comp[a]
        while comp[b] >= 0:
            b = comp[b]
        if a != b:
            if comp[a] > comp[b]:
                a, b = b, a
            comp[a] += comp[b]
            comp[b] = a
            gained += w
            joined += 1
            if joined == want:
                break
    return gained, joined


def _dense_kruskal(values, vertices, edges):
    """Threshold Kruskal for graphs with far more edges than vertices.

    Sorting every edge is wasteful when only a sliver of the lightest
    can enter the tree. A strided sample estimates a weight cutoff
    that keeps a few thousand candidates; those are sorted and
    scanned. If components remain -- classically one vertex whose
    edges are all heavy -- a second pass gathers only the edges that
    cross between components and scans those in weight order. This
    stays exact: intra-component edges can never join, and every
    crossing edge is still considered lightest first. No crossing
    edge means the graph is disconnected.
    """
    comp = [-1] * vertices
    want = vertices - 1

    def scan_positions(positions):
        gained = 0
        joined = 0
        for pos in positions:
            a = values[pos - 2]
            b = values[pos - 1]
            if a == b:
                continue
            while comp[a] >= 0:
                a = comp[a]
            while comp[b] >= 0:
                b = comp[b]
            if a != b:
                if comp[a] > comp[b]:
                    a, b = b, a
                comp[a] += comp[b]
                comp[b] = a
                gained += values[pos]
                joined += 1
        return gained, joined

    # About two thousand sample points pin the cutoff quantile down
    # well enough; a bigger sample costs more than it saves.
    stride = edges // 2048 or 1
    sample = sorted(values[4::3 * stride])
    keep = 6 * vertices
    if keep > edges // 4:
        keep = edges // 4
    rank = int(keep / edges * len(sample) * 1.3) + 10
    if rank >= len(sample):
        rank = len(sample) - 1
    cutoff = sample[rank]

    positions = [p for p in range(4, 4 + 3 * edges, 3) if values[p] <= cutoff]
    positions.sort(key=values.__getitem__)
    total, joined = scan_positions(positions)

    while joined < want:
        roots = []
        for vertex in range(vertices):
            root = vertex
            while comp[root] >= 0:
                root = comp[root]
            roots.append(root)
        positions = [
            p
            for p in range(4, 4 + 3 * edges, 3)
            if values[p] > cutoff and roots[values[p - 2]] != roots[values[p - 1]]
        ]
        if not positions:
            return -1
        positions.sort(key=values.__getitem__)
        gained, extra = scan_positions(positions)
        total += gained
        joined += extra
        cutoff = -1  # later rounds reconsider every weight
    return total


def main():
    # Grading convention: one file in /input, answer in /output.
    try:
        listing = os.listdir("/input")[0]
        stem = listing.rsplit(".", 1)[0]
        source = "/input/" + listing
        target = "/output/" + stem + ".out"
    except Exception:
        import sys

        source = sys.argv[1]
        target = sys.argv[2]

    with open(source, "rb") as handle:
        raw = handle.read()

    # The header alone settles the trivial cases before any big parse.
    newline = raw.find(b"\n")
    header = (raw if newline < 0 else raw[:newline]).split()
    vertices = int(header[0])
    edges = int(header[1]) if len(header) > 1 else 0

    if vertices == 1:
        _emit(target, 0)
    if edges < vertices - 1:
        _emit(target, -1)

    values = _read_ints(raw, edges)

    if edges > 10 * vertices:
        _emit(target, _dense_kruskal(values, vertices, edges))

    if edges > 5 * vertices // 2:
        # Two shapes make a full sort mostly wasted work, and a strided
        # weight sample recognises both. A tiny weight range buckets
        # edges by weight with no sorting at all. A zero-heavy graph
        # unions all zero edges first -- their relative order is
        # irrelevant -- after which only edges crossing between the
        # resulting components need sorting. Both routes are exact
        # Kruskal: edges are considered in nondecreasing weight order
        # and every crossing edge is considered.
        stride = edges // 512 or 1
        sample = values[4::3 * stride]
        weights = values[4::3] if max(sample) <= 64 else None
        if weights is not None and max(weights) <= 64:
            tails = values[2::3]
            heads = values[3::3]
            buckets = [[] for _ in range(max(weights) + 1)]
            for index, weight in enumerate(weights):
                buckets[weight].append(index)
            comp = [-1] * vertices
            total = 0
            joined = 0
            want = vertices - 1
            for weight, bucket in enumerate(buckets):
                for index in bucket:
                    a = tails[index]
                    b = heads[index]
                    if a == b:
                        continue
                    while comp[a] >= 0:
                        a = comp[a]
                    while comp[b] >= 0:
                        b = comp[b]
                    if a != b:
                        if comp[a] > comp[b]:
                            a, b = b, a
                        comp[a] += comp[b]
                        comp[b] = a
                        total += weight
                        joined += 1
                        if joined == want:
                            break
                if joined == want:
                    break
            _emit(target, total if joined == want else -1)
        elif sample.count(0) * 5 >= len(sample) * 2:
            comp = [-1] * vertices
            joined = 0
            want = vertices - 1
            for pos in [p for p in range(4, 4 + 3 * edges, 3) if not values[p]]:
                a = values[pos - 2]
                b = values[pos - 1]
                if a == b:
                    continue
                while comp[a] >= 0:
                    a = comp[a]
                while comp[b] >= 0:
                    b = comp[b]
                if a != b:
                    if comp[a] > comp[b]:
                        a, b = b, a
                    comp[a] += comp[b]
                    comp[b] = a
                    joined += 1
                    if joined == want:
                        break
            total = 0
            if joined < want:
                roots = []
                for vertex in range(vertices):
                    root = vertex
                    while comp[root] >= 0:
                        root = comp[root]
                    roots.append(root)
                positions = [
                    p
                    for p in range(4, 4 + 3 * edges, 3)
                    if values[p] and roots[values[p - 2]] != roots[values[p - 1]]
                ]
                positions.sort(key=values.__getitem__)
                for pos in positions:
                    a = values[pos - 2]
                    b = values[pos - 1]
                    while comp[a] >= 0:
                        a = comp[a]
                    while comp[b] >= 0:
                        b = comp[b]
                    if a != b:
                        if comp[a] > comp[b]:
                            a, b = b, a
                        comp[a] += comp[b]
                        comp[b] = a
                        total += values[pos]
                        joined += 1
                        if joined == want:
                            break
            _emit(target, total if joined == want else -1)

    # A sparse graph often hides an isolated vertex; building the set
    # of touched vertices at C speed answers -1 without any sorting.
    if edges < 3 * vertices and len(set(values[2::3] + values[3::3])) < vertices:
        _emit(target, -1)

    # General route: order edge indices by weight, then gather the
    # three columns in that order. itemgetter fetches each column in
    # one C pass, and the scan then walks sequential columns through
    # zip rather than chasing strided positions in the flat list.
    tails = values[2::3]
    heads = values[3::3]
    weights = values[4::3]
    order = sorted(range(edges), key=weights.__getitem__)
    # A single-index itemgetter yields a scalar instead of a tuple,
    # so one edge keeps its columns untouched.
    if edges == 1:
        sorted_tails, sorted_heads, sorted_weights = tails, heads, weights
    else:
        gather = itemgetter(*order)
        sorted_tails = gather(tails)
        sorted_heads = gather(heads)
        sorted_weights = gather(weights)

    # Union-find state: a root stores the negated size of its tree.
    comp = [-1] * vertices
    total, joined = _join_scan(
        zip(sorted_tails, sorted_heads, sorted_weights), comp, vertices - 1
    )
    _emit(target, total if joined == vertices - 1 else -1)


if __name__ == "__main__":
    main()
