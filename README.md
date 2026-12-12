# Minimum Spanning Tree Blitz: Fastest Solver Wins

![make.fun](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa.svg)
![rank](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa/akdeaso/mst-blitz-fastest-solver/rank.svg)
![reward](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa/akdeaso/mst-blitz-fastest-solver/reward.svg)

Entry for the [make.fun bounty](https://make.fun/bounty/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa).

`main.py` (Python 3.13, standard library only) reads the graph from
`/input/<id>.in` and writes the exact total weight of a minimum spanning
tree — or `-1` when the graph is disconnected — to `/output/<id>.out`.

Approach: Kruskal's algorithm tuned for CPython.

- The header is parsed first so trivial cases (one vertex, too few edges)
  skip the full parse.
- The whole file is tokenised and converted with `map(int, data.split())`,
  then split into parallel `us` / `vs` / `ws` lists by strided slicing.
- A vertex touched by no edge is detected with C-speed set building,
  which answers `-1` without sorting.
- Normally edge indices are sorted by weight with
  `sorted(range(m), key=ws.__getitem__)` — a C-level key lookup, no
  tuples built. For dense graphs (`m > 10 * n`) edges are packed into
  single integers `(w << 32) | (u << 16) | v` and heapified instead, so
  only the lightest edges are ever popped.
- Union-find stores the negated component size at each root, with path
  halving inlined in the scan loop; the scan stops as soon as `n - 1`
  edges are taken. Weights and the total are exact Python integers.
- Once the output file is written and closed, the process exits via
  `os._exit(0)`, skipping interpreter teardown that would otherwise
  free hundreds of thousands of parsed integers one by one.
