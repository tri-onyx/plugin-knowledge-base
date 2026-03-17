# KnowledgeBase

A CLI tool for managing a DAG-based knowledge base as markdown files with YAML frontmatter, stored in a git repository.

Claims are organized as a directed acyclic graph (DAG) with two node types:

- **Leaf nodes** — grounded in external sources (URLs, papers, etc.)
- **Synthesis nodes** — derived from other nodes via `supported_by` references

Levels are computed automatically: leaves are level 0, synthesis nodes are `max(dependency levels) + 1`.

## Installation

Requires Python 3.11+.

```sh
uv tool install .
```

Or run directly from the project:

```sh
uv run kb <command>
```

## Quick start

```sh
# Add a leaf node backed by an external source
kb add leaf --title "Python uses reference counting" \
  --source "https://docs.python.org/3/c-api/refcounting.html" \
  --tags python,memory

# Add a synthesis node that builds on existing nodes
kb add synthesis --title "CPython memory model overview" \
  --supported-by n_3f8a1b \
  --tags python,memory

# View a node (includes computed DAG level)
kb show n_3f8a1b
kb show n_3f8a1b --json

# Traverse the DAG
kb traverse n_48849c --direction down
kb traverse n_3f8a1b --direction up --depth 2

# Update a node
kb update n_3f8a1b --title "New title" --add-tag gc --remove-tag old

# Delete a node (with cascade for dependents)
kb delete n_3f8a1b --cascade --force

# Validate DAG integrity
kb validate
kb validate --fix   # repair reverse index inconsistencies
```

## Commands

| Command | Description |
|---|---|
| `kb add leaf` | Create a leaf node with external sources |
| `kb add synthesis` | Create a synthesis node from existing nodes |
| `kb show <id>` | Display node details with computed level |
| `kb update <id>` | Modify title, tags, dependencies, status, body, decay |
| `kb delete <id>` | Delete a node (`--cascade` removes dependents, `--force` skips confirmation) |
| `kb traverse <id>` | Visualize the DAG as a tree (`--direction up\|down\|both`, `--depth N`) |
| `kb validate` | Check for cycles, broken references, and index inconsistencies |

All commands require a git repository by default. Use `--no-repo-check` to override.

## Node schema

Nodes are stored as markdown files in `nodes/` with YAML frontmatter:

```yaml
---
id: "n_3f8a1b"
created: "2026-03-15T14:30:00Z"
last_verified: "2026-03-15T14:30:00Z"
verification_due: "2026-04-15T14:30:00Z"
decay_days: 30
status: "valid"              # valid | degraded | invalid | pending
node_type: "leaf"            # leaf | synthesis
supports: []                 # reverse index (auto-managed)
supported_by: []             # dependencies (empty for leaves)
external_sources:            # required for leaves, empty for synthesis
  - type: "url"
    ref: "https://..."
    accessed: "2026-03-15T14:30:00Z"
    snapshot_hash: "sha256:abc123..."
tags: ["data-retention"]
language: "en"
query_origin: "optional question"
---

# Claim title

Body content goes here.
```

## Project structure

```
KnowledgeBase/
├── pyproject.toml
├── src/kb/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py            # Typer CLI commands
│   ├── models.py         # Pydantic models and validation
│   ├── storage.py        # File I/O and repo root detection
│   ├── graph.py          # Level computation, traversal, cycle detection
│   └── validate.py       # DAG invariant checks
├── tests/
│   ├── conftest.py       # Fixtures and node helpers
│   ├── test_models.py
│   ├── test_storage.py
│   ├── test_graph.py
│   ├── test_validate.py
│   └── test_cli.py
└── nodes/                 # Knowledge base nodes (n_*.md files)
```

## Development

```sh
# Install dependencies
uv sync

# Run tests
uv run pytest

# Run a specific test file
uv run pytest tests/test_graph.py -v
```
