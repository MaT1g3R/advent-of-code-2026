"""Graph traversal and shortest-path algorithms."""

import heapq
from collections import deque
from collections.abc import Callable, Hashable, Iterable


def bfs_distances[Node: Hashable](
    start: Node,
    neighbours: Callable[[Node], Iterable[Node]],
) -> dict[Node, int]:
    """Compute shortest unweighted distances from `start` to all reachable nodes."""
    distances: dict[Node, int] = {start: 0}
    queue: deque[Node] = deque([start])

    while queue:
        node = queue.popleft()
        next_dist = distances[node] + 1
        for nxt in neighbours(node):
            if nxt not in distances:
                distances[nxt] = next_dist
                queue.append(nxt)

    return distances


def dijkstra[Node: Hashable](
    start: Node,
    neighbours: Callable[[Node], Iterable[tuple[Node, int]]],
) -> dict[Node, int]:
    """Compute shortest non-negative weighted distances from `start` to all reachable nodes."""
    distances: dict[Node, int] = {start: 0}
    # Tie-breaker counter prevents Python from comparing Node instances when costs are equal.
    counter = 0
    heap: list[tuple[int, int, Node]] = [(0, counter, start)]

    while heap:
        cost, _, node = heapq.heappop(heap)
        if cost > distances[node]:
            continue
        for nxt, weight in neighbours(node):
            if weight < 0:
                raise ValueError(f"Dijkstra requires non-negative edge weights, got {weight}")
            new_cost = cost + weight
            if new_cost < distances.get(nxt, float("inf")):
                distances[nxt] = new_cost
                counter += 1
                heapq.heappush(heap, (new_cost, counter, nxt))

    return distances
