from __future__ import annotations

from kb.graph import update_reverse_edges
from kb.storage import read_all_nodes, write_node
from kb.validate import validate_all
from tests.conftest import make_leaf, make_synthesis


def test_validate_clean(repo_root):
    leaf = make_leaf()
    synth = make_synthesis()
    write_node(repo_root, leaf)
    write_node(repo_root, synth)

    # Fix reverse edges
    nodes = read_all_nodes(repo_root)
    update_reverse_edges(nodes)
    for n in nodes.values():
        write_node(repo_root, n)

    errors = validate_all(repo_root)
    assert errors == []


def test_validate_missing_reference(repo_root):
    synth = make_synthesis(supported_by=["n_nonexistent"])
    write_node(repo_root, synth)
    errors = validate_all(repo_root)
    assert any("non-existent dependency" in e for e in errors)


def test_validate_reverse_index_mismatch(repo_root):
    leaf = make_leaf()
    synth = make_synthesis()
    write_node(repo_root, leaf)
    write_node(repo_root, synth)
    # Don't update reverse edges — supports will be empty but should contain synth
    errors = validate_all(repo_root)
    assert any("supports mismatch" in e for e in errors)


def test_validate_fix(repo_root):
    leaf = make_leaf()
    synth = make_synthesis()
    write_node(repo_root, leaf)
    write_node(repo_root, synth)
    # First validate should find mismatches
    errors = validate_all(repo_root, fix=True)
    assert len(errors) > 0
    # After fix, should be clean
    errors = validate_all(repo_root)
    assert errors == []
