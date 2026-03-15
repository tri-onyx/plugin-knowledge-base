from __future__ import annotations

import os
from pathlib import Path

import pytest
from typer.testing import CliRunner

from kb.cli import app
from kb.storage import list_all_node_ids, read_node

runner = CliRunner()


@pytest.fixture
def cli_root(tmp_path: Path, monkeypatch):
    """Set up a tmp git repo and cd into it."""
    (tmp_path / ".git").mkdir()
    (tmp_path / "nodes").mkdir()
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_add_leaf(cli_root):
    result = runner.invoke(app, [
        "add", "leaf",
        "--title", "Test Claim",
        "--source", "https://example.com",
        "--tags", "test",
    ])
    assert result.exit_code == 0
    assert "Created leaf node" in result.output
    ids = list_all_node_ids(cli_root)
    assert len(ids) == 1


def test_add_synthesis(cli_root):
    # First add a leaf
    runner.invoke(app, [
        "add", "leaf",
        "--title", "Base Claim",
        "--source", "https://example.com",
    ])
    leaf_id = list_all_node_ids(cli_root)[0]

    result = runner.invoke(app, [
        "add", "synthesis",
        "--title", "Derived Claim",
        "--supported-by", leaf_id,
        "--tags", "derived",
    ])
    assert result.exit_code == 0
    assert "Created synthesis node" in result.output


def test_add_synthesis_bad_ref(cli_root):
    result = runner.invoke(app, [
        "add", "synthesis",
        "--title", "Bad",
        "--supported-by", "n_nonexistent",
    ])
    assert result.exit_code == 1


def test_show(cli_root):
    runner.invoke(app, [
        "add", "leaf",
        "--title", "Show Test",
        "--source", "https://example.com",
    ])
    node_id = list_all_node_ids(cli_root)[0]
    result = runner.invoke(app, ["show", node_id])
    assert result.exit_code == 0
    assert "Show Test" in result.output
    assert "leaf" in result.output


def test_show_json(cli_root):
    runner.invoke(app, [
        "add", "leaf",
        "--title", "JSON Test",
        "--source", "https://example.com",
    ])
    node_id = list_all_node_ids(cli_root)[0]
    result = runner.invoke(app, ["show", node_id, "--json"])
    assert result.exit_code == 0
    assert "computed_level" in result.output


def test_update(cli_root):
    runner.invoke(app, [
        "add", "leaf",
        "--title", "Original",
        "--source", "https://example.com",
        "--tags", "old",
    ])
    node_id = list_all_node_ids(cli_root)[0]
    result = runner.invoke(app, [
        "update", node_id,
        "--title", "Updated",
        "--add-tag", "new",
        "--remove-tag", "old",
    ])
    assert result.exit_code == 0
    node = read_node(cli_root, node_id)
    assert node.title == "Updated"
    assert "new" in node.frontmatter.tags
    assert "old" not in node.frontmatter.tags


def test_delete(cli_root):
    runner.invoke(app, [
        "add", "leaf",
        "--title", "To Delete",
        "--source", "https://example.com",
    ])
    node_id = list_all_node_ids(cli_root)[0]
    result = runner.invoke(app, ["delete", node_id, "--force"])
    assert result.exit_code == 0
    assert list_all_node_ids(cli_root) == []


def test_delete_cascade(cli_root):
    runner.invoke(app, [
        "add", "leaf",
        "--title", "Base",
        "--source", "https://example.com",
    ])
    leaf_id = list_all_node_ids(cli_root)[0]
    runner.invoke(app, [
        "add", "synthesis",
        "--title", "Derived",
        "--supported-by", leaf_id,
    ])
    result = runner.invoke(app, ["delete", leaf_id, "--cascade", "--force"])
    assert result.exit_code == 0
    assert list_all_node_ids(cli_root) == []


def test_traverse(cli_root):
    runner.invoke(app, [
        "add", "leaf",
        "--title", "Base",
        "--source", "https://example.com",
    ])
    leaf_id = list_all_node_ids(cli_root)[0]
    runner.invoke(app, [
        "add", "synthesis",
        "--title", "Derived",
        "--supported-by", leaf_id,
    ])
    ids = list_all_node_ids(cli_root)
    synth_id = [i for i in ids if i != leaf_id][0]

    result = runner.invoke(app, ["traverse", synth_id, "--direction", "down"])
    assert result.exit_code == 0
    assert leaf_id in result.output


def test_validate_clean(cli_root):
    runner.invoke(app, [
        "add", "leaf",
        "--title", "Valid",
        "--source", "https://example.com",
    ])
    result = runner.invoke(app, ["validate"])
    assert result.exit_code == 0
    assert "All checks passed" in result.output


def test_no_repo_check(tmp_path, monkeypatch):
    """Test --no-repo-check works without git repo."""
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, [
        "add", "leaf",
        "--title", "No Repo",
        "--source", "https://example.com",
        "--no-repo-check",
    ])
    assert result.exit_code == 0
