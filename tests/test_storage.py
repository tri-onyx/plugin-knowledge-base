from __future__ import annotations

import pytest

from kb.storage import (
    delete_node_file,
    list_all_node_ids,
    read_all_nodes,
    read_node,
    write_node,
)
from tests.conftest import make_leaf, make_synthesis


def test_write_and_read_leaf(repo_root):
    node = make_leaf(body="Some content here.")
    write_node(repo_root, node)

    loaded = read_node(repo_root, "n_aaa111")
    assert loaded.title == "Test Leaf"
    assert loaded.body == "Some content here."
    assert loaded.frontmatter.id == "n_aaa111"
    assert loaded.frontmatter.node_type == "leaf"
    assert len(loaded.frontmatter.external_sources) == 1


def test_write_and_read_synthesis(repo_root):
    write_node(repo_root, make_leaf())
    node = make_synthesis(body="Derived claim.")
    write_node(repo_root, node)

    loaded = read_node(repo_root, "n_bbb222")
    assert loaded.title == "Test Synthesis"
    assert loaded.body == "Derived claim."
    assert loaded.frontmatter.supported_by == ["n_aaa111"]


def test_list_all_node_ids(repo_root):
    write_node(repo_root, make_leaf())
    write_node(repo_root, make_synthesis())
    ids = list_all_node_ids(repo_root)
    assert sorted(ids) == ["n_aaa111", "n_bbb222"]


def test_read_all_nodes(repo_root):
    write_node(repo_root, make_leaf())
    write_node(repo_root, make_synthesis())
    nodes = read_all_nodes(repo_root)
    assert len(nodes) == 2
    assert "n_aaa111" in nodes
    assert "n_bbb222" in nodes


def test_delete_node(repo_root):
    write_node(repo_root, make_leaf())
    assert list_all_node_ids(repo_root) == ["n_aaa111"]
    delete_node_file(repo_root, "n_aaa111")
    assert list_all_node_ids(repo_root) == []


def test_read_nonexistent_node(repo_root):
    with pytest.raises(FileNotFoundError):
        read_node(repo_root, "n_nonexistent")


def test_delete_nonexistent_node(repo_root):
    with pytest.raises(FileNotFoundError):
        delete_node_file(repo_root, "n_nonexistent")
