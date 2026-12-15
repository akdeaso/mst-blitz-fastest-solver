# Minimum Spanning Tree Blitz: Fastest Solver Wins

![make.fun](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa.svg)
![rank](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa/akdeaso/mst-blitz-fastest-solver/rank.svg)
![reward](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa/akdeaso/mst-blitz-fastest-solver/reward.svg)

Submission for the [make.fun bounty](https://make.fun/bounty/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa).

The program is `main.py`, Python 3.13 with the standard library only.
It reads one graph from `/input/<id>.in` and writes the exact weight
of a minimum spanning tree to `/output/<id>.out`, or `-1` when the
graph has no spanning tree because it is disconnected.

How it stays fast, in the order the code runs:

- Only the header line is read first, so a single vertex or too few
  edges to connect the graph are answered without parsing the file.
- The body becomes one flat list of exact integers in a single C
  pass. Decimal integers separated by spaces and newlines turn into
  a JSON array when both separators are translated to commas, and
  the `_json` C scanner parses that literal directly; a split-and-map
  parse remains as the fallback for anything unexpected.
- Cyclic garbage collection is off: the solver allocates only flat
  lists of ints, so collection scans could never reclaim anything.
- Very dense graphs never sort all their edges. A cutoff estimated
  from a strided weight sample keeps a few thousand lightest
  candidates; if components remain afterwards, one more pass picks
  out just the edges crossing between components and finishes the
  Kruskal scan on those, lightest first. That is still exact, and
  a missing crossing edge proves the graph disconnected.
- When edges outnumber vertices by more than two and a half to one,
  a weight sample checks two cheaper shapes first: a tiny weight
  range is bucketed by weight with no sort, and a zero-heavy graph
  unions every zero edge before sorting only the edges that cross
  between the components those unions created.
- Sparse graphs check for an isolated vertex by building the set of
  touched endpoints at C speed, answering `-1` with no sort at all.
- Otherwise edge indices are sorted by weight and the endpoint and
  weight columns are gathered in that order with
  `operator.itemgetter`, one C pass per column. The Kruskal scan
  then walks three sequential columns through `zip` instead of
  chasing strided positions back into the flat list.
- Union-find keeps the negated component size at each root and is
  inlined in the scan, which stops once the tree is complete.
  Weights and totals are exact Python integers throughout, so sums
  beyond 64 bits are written in full.
- After the answer file is closed the process exits through
  `os._exit(0)`, skipping teardown that would free the parsed
  integers one at a time.
