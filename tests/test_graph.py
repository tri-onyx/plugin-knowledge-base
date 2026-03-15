from __future__ import annotations

import pytest

from kb.graph import (
    compute_all_levels,
    compute_level,
    detect_cycles,
    get_dependents,
    traverse,
    update_reverse_edges,
)
from kb.storage import read_all_nodes, write_node
from tests.conftest import make_leaf, make_synthesis


def _build_nodes(repo_root):
    """Build a small DAG: leaf1, leaf2 -> synth1 -> synth2."""
    leaf1 = make_leaf("n_leaf01", "Leaf 1", "https://example.com/1")
    leaf2 = make_leaf("n_leaf02", "Leaf 2", "https://example.com/2")
    synth1 = make_synthesis("n_syn01", "Synthesis 1", ["n_leaf01", "n_leaf02"])
    synth2 = make_synthesis("n_syn02", "Synthesis 2", ["n_syn01"])

    for n in [leaf1, leaf2, synth1, synth2]:
        write_node(repo_root, n)

    nodes = read_all_nodes(repo_root)
    update_reverse_edges(nodes)
    return nodes


def test_compute_level_leaf(repo_root):
    nodes = _build_nodes(repo_root)
    assert compute_level(nodes, "n_leaf01") == 0
    assert compute_level(nodes, "n_leaf02") == 0


def test_compute_level_synthesis(repo_root):
    nodes = _build_nodes(repo_root)
    assert compute_level(nodes, "n_syn01") == 1
    assert compute_level(nodes, "n_syn02") == 2


def test_compute_all_levels(repo_root):
    nodes = _build_nodes(repo_root)
    levels = compute_all_levels(nodes)
    assert levels == {"n_leaf01": 0, "n_leaf02": 0, "n_syn01": 1, "n_syn02": 2}


def test_traverse_down(repo_root):
    nodes = _build_nodes(repo_root)
    tree = traverse(nodes, "n_syn02", direction="down")
    assert tree["id"] == "n_syn02"
    assert len(tree["children"]) == 1
    assert tree["children"][0]["id"] == "n_syn01"


def test_traverse_up(repo_root):
    nodes = _build_nodes(repo_root)
    tree = traverse(nodes, "n_leaf01", direction="up")
    assert tree["id"] == "n_leaf01"
    assert len(tree["children"]) >= 1


def test_traverse_with_depth(repo_root):
    nodes = _build_nodes(repo_root)
    tree = traverse(nodes, "n_syn02", direction="down", max_depth=1)
    assert tree["id"] == "n_syn02"
    assert len(tree["children"]) == 1
    # depth=1 means we get immediate children but not deeper
    assert tree["children"][0]["children"] == []


def test_get_dependents(repo_root):
    nodes = _build_nodes(repo_root)
    deps = get_dependents(nodes, "n_leaf01")
    assert "n_syn01" in deps
    assert "n_syn02" in deps


def test_update_reverse_edges(repo_root):
    nodes = _build_nodes(repo_root)
    update_reverse_edges(nodes)
    assert "n_syn01" in nodes["n_leaf01"].frontmatter.supports
    assert "n_syn01" in nodes["n_leaf02"].frontmatter.supports
    assert "n_syn02" in nodes["n_syn01"].frontmatter.supports


def test_detect_cycles_none(repo_root):
    nodes = _build_nodes(repo_root)
    assert detect_cycles(nodes) is None


def test_detect_cycles_found(repo_root):
    nodes = _build_nodes(repo_root)
    # Manually introduce a cycle: syn02 -> syn01 -> leaf01, and leaf01 -> syn02
    nodes["n_leaf01"].frontmatter.supported_by = ["n_syn02"]
    cycle = detect_cycles(nodes)
    assert cycle is not None


def test_traverse_nonexistent(repo_root):
    nodes = _build_nodes(repo_root)
    with pytest.raises(KeyError):
        traverse(nodes, "n_nonexistent")
