"""32 Road Networks: shortest paths from dispatch hubs, fastest Python.

Reads /input/<id>.in: T maps, each 'N M S', a line of S hub indices,
then M directed roads 'u v w' with non-negative weights.  For every
map it writes one line to /output/<id>.out: the number of reachable
nodes and the sum of their shortest distances from the nearest hub.
With explicit file arguments it reads and writes those instead (how
the public examples run locally); with no /input directory it falls
back to stdin/stdout.

The work is split in three: a cursor walks the flat integer stream
map by map, each map becomes tuple adjacency, and a lazy-deletion
multi-source Dijkstra (C heap imported straight from _heapq, so no
Python module is compiled on the timed run) settles every reachable
node exactly once, accumulating the count and the distance sum as
nodes settle.
"""

import os
import sys
from _heapq import heappop, heappush

INF = 1 << 62


class Cursor:
    """Position in the flat list of every integer in the input."""

    __slots__ = ("numbers", "pos")

    def __init__(self, numbers):
        self.numbers = numbers
        self.pos = 0

    def take(self, count):
        start = self.pos
        self.pos = start + count
        return self.numbers[start:self.pos]


def build_adjacency(cursor, node_count, road_count):
    """Consume road_count 'u v w' triples into tuple adjacency."""
    adjacency = [[] for _ in range(node_count)]
    append_edge = [edges.append for edges in adjacency]
    numbers = cursor.numbers
    pos = cursor.pos
    end = pos + 3 * road_count
    while pos < end:
        append_edge[numbers[pos]]((numbers[pos + 1], numbers[pos + 2]))
        pos += 3
    cursor.pos = pos
    return adjacency


def settle(adjacency, hubs):
    """(reachable count, distance sum) from the nearest hub.

    Every hub starts at distance 0 in one heap, so the first time a
    node leaves the heap with its recorded distance it is settled
    at its shortest distance; stale heap entries are skipped.
    Zero-weight roads, parallel roads and self-loops need no special
    case: a relaxation only pushes when it strictly improves.
    """
    dist = [INF] * len(adjacency)
    heap = []
    for hub in hubs:
        if dist[hub] != 0:
            dist[hub] = 0
            heappush(heap, (0, hub))
    reachable = 0
    total = 0
    push = heappush
    pop = heappop
    while heap:
        d, u = pop(heap)
        if d != dist[u]:
            continue
        reachable += 1
        total += d
        for v, w in adjacency[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                push(heap, (nd, v))
    return reachable, total


def solve(data):
    """Input bytes -> output bytes, one line per map, input order."""
    numbers = list(map(int, data.split()))
    if not numbers:
        return b""
    cursor = Cursor(numbers)
    map_count = cursor.take(1)[0]
    lines = []
    for _ in range(map_count):
        node_count, road_count, hub_count = cursor.take(3)
        hubs = cursor.take(hub_count)
        adjacency = build_adjacency(cursor, node_count, road_count)
        reachable, total = settle(adjacency, hubs)
        lines.append(f"{reachable} {total}")
    return ("\n".join(lines) + "\n").encode()


def write_output(path, payload):
    """Write via a staging file in the output directory, mode 0644.

    The staging file lives beside the target (never deleting the
    output directory itself) and is renamed over it, so a reader
    only ever sees the complete answer.
    """
    directory = os.path.dirname(path) or "."
    staging = os.path.join(directory, ".staging-" + os.path.basename(path))
    fd = os.open(staging, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        os.write(fd, payload)
    finally:
        os.close(fd)
    os.chmod(staging, 0o644)
    os.replace(staging, path)


def main(argv):
    if len(argv) > 2:
        with open(argv[1], "rb") as handle:
            data = handle.read()
        write_output(argv[2], solve(data))
        return 0
    try:
        names = sorted(name for name in os.listdir("/input")
                       if name.endswith(".in"))
    except OSError:
        names = []
    if not names:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))
        return 0
    for name in names:
        with open(os.path.join("/input", name), "rb") as handle:
            data = handle.read()
        write_output(os.path.join("/output", name[:-3] + ".out"),
                     solve(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
