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
- The whole file is parsed into one flat list of exact Python ints in a
  single C pass: the input format is plain decimal integers separated by
  single spaces and LFs, so translating both separators to commas turns
  the file into a JSON array literal for the standard library's C scanner
  (`_json.make_scanner`), with no intermediate token objects. Any
  unexpected byte or scanner problem falls back to
  `list(map(int, data.split()))`.
- A vertex touched by no edge is detected with C-speed set building on
  sparse graphs, which answers `-1` without sorting.
- On the general path, edge indices are sorted by weight and the three
  columns are materialised in that order with `operator.itemgetter`
  (one C gather per column), so the Kruskal scan walks three sequential
  columns through `zip` instead of chasing strided indices into the flat
  list. Cyclic GC is disabled: the solver builds only acyclic lists of
  ints and exits via `os._exit`.
- Union-find stores the negated component size at each root, inlined in
  the scan loop; the scan stops as soon as `n - 1` edges are taken.
  Weights and the total are exact Python integers.
- Once the output file is written and closed, the process exits via
  `os._exit(0)`, skipping interpreter teardown that would otherwise
  free hundreds of thousands of parsed integers one by one.

- Dense graphs (`m > 10n`) skip the full sort: a weight threshold
  estimated from a strided sample of the weights keeps only a few
  thousand lightest candidate edges to sort and scan. If that leaves
  several components (for example one vertex whose edges are all
  heavy, which forces a plain Kruskal scan through nearly the whole
  sorted list), a second pass collects only the edges joining
  different components and finishes Kruskal on them in weight order.
  That is exact -- an edge inside a component can never join the tree,
  and every cross-component edge is considered lightest first -- and
  it answers `-1` when no cross-component edge remains.
