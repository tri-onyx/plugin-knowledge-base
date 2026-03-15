from __future__ import annotations

from pathlib import Path

from kb.graph import detect_cycles, update_reverse_edges
from kb.storage import read_all_nodes, write_node


def validate_all(root: Path, fix: bool = False) -> list[str]:
    errors: list[str] = []
    nodes = read_all_nodes(root)

    # Check for cycles
    cycle = detect_cycles(nodes)
    if cycle:
        errors.append(f"Cycle detected: {' -> '.join(cycle)}")

    # Check referential integrity
    all_ids = set(nodes.keys())
    for nid, node in nodes.items():
        for dep in node.frontmatter.supported_by:
            if dep not in all_ids:
                errors.append(f"Node {nid} references non-existent dependency {dep}")
        for sup in node.frontmatter.supports:
            if sup not in all_ids:
                errors.append(f"Node {nid} has non-existent supporter {sup}")

    # Check reverse index consistency
    expected_supports: dict[str, list[str]] = {nid: [] for nid in nodes}
    for nid, node in nodes.items():
        for dep in node.frontmatter.supported_by:
            if dep in expected_supports:
                expected_supports[dep].append(nid)

    for nid, node in nodes.items():
        actual = sorted(node.frontmatter.supports)
        expected = sorted(expected_supports.get(nid, []))
        if actual != expected:
            errors.append(
                f"Node {nid} supports mismatch: has {actual}, expected {expected}"
            )
            if fix:
                node.frontmatter.supports = expected_supports.get(nid, [])

    if fix:
        update_reverse_edges(nodes)
        for node in nodes.values():
            write_node(root, node)

    return errors
