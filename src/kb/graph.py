from __future__ import annotations

from kb.models import Node


def compute_level(nodes: dict[str, Node], node_id: str, _visited: set[str] | None = None) -> int:
    visited = _visited or set()
    if node_id in visited:
        raise ValueError(f"Cycle detected involving node {node_id}")
    visited.add(node_id)

    node = nodes[node_id]
    if node.frontmatter.node_type == "leaf":
        return 0
    if not node.frontmatter.supported_by:
        return 0
    return max(compute_level(nodes, dep, visited.copy()) for dep in node.frontmatter.supported_by) + 1


def compute_all_levels(nodes: dict[str, Node]) -> dict[str, int]:
    return {nid: compute_level(nodes, nid) for nid in nodes}


def traverse(
    nodes: dict[str, Node],
    start_id: str,
    direction: str = "down",
    max_depth: int | None = None,
) -> dict:
    if start_id not in nodes:
        raise KeyError(f"Node {start_id} not found")

    result: dict = {"id": start_id, "title": nodes[start_id].title, "children": []}
    visited = {start_id}
    queue: list[tuple[dict, str, int]] = [(result, start_id, 0)]

    while queue:
        parent_dict, nid, depth = queue.pop(0)
        if max_depth is not None and depth >= max_depth:
            continue

        node = nodes[nid]
        neighbors: list[str] = []
        if direction in ("down", "both"):
            neighbors.extend(node.frontmatter.supported_by)
        if direction in ("up", "both"):
            neighbors.extend(node.frontmatter.supports)

        for neighbor_id in neighbors:
            if neighbor_id not in visited and neighbor_id in nodes:
                visited.add(neighbor_id)
                child: dict = {"id": neighbor_id, "title": nodes[neighbor_id].title, "children": []}
                parent_dict["children"].append(child)
                queue.append((child, neighbor_id, depth + 1))

    return result


def get_dependents(nodes: dict[str, Node], node_id: str) -> set[str]:
    dependents: set[str] = set()
    queue = [node_id]
    while queue:
        current = queue.pop(0)
        for nid, node in nodes.items():
            if current in node.frontmatter.supported_by and nid not in dependents:
                dependents.add(nid)
                queue.append(nid)
    return dependents


def update_reverse_edges(nodes: dict[str, Node]) -> dict[str, Node]:
    # Clear all supports
    for node in nodes.values():
        node.frontmatter.supports = []
    # Recompute from supported_by
    for nid, node in nodes.items():
        for dep_id in node.frontmatter.supported_by:
            if dep_id in nodes:
                nodes[dep_id].frontmatter.supports.append(nid)
    return nodes


def detect_cycles(nodes: dict[str, Node]) -> list[str] | None:
    WHITE, GRAY, BLACK = 0, 1, 2
    color: dict[str, int] = {nid: WHITE for nid in nodes}
    path: list[str] = []

    def dfs(nid: str) -> list[str] | None:
        color[nid] = GRAY
        path.append(nid)
        for dep in nodes[nid].frontmatter.supported_by:
            if dep not in nodes:
                continue
            if color[dep] == GRAY:
                cycle_start = path.index(dep)
                return path[cycle_start:]
            if color[dep] == WHITE:
                result = dfs(dep)
                if result:
                    return result
        path.pop()
        color[nid] = BLACK
        return None

    for nid in nodes:
        if color[nid] == WHITE:
            result = dfs(nid)
            if result:
                return result
    return None
