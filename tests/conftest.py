from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from kb.models import ExternalSource, Node, NodeFrontmatter
from kb.storage import ensure_directories, write_node


@pytest.fixture
def repo_root(tmp_path: Path) -> Path:
    """Create a temporary git repo root with nodes directory."""
    (tmp_path / ".git").mkdir()
    ensure_directories(tmp_path)
    return tmp_path


def make_leaf(
    node_id: str = "n_aaa111",
    title: str = "Test Leaf",
    source_ref: str = "https://example.com",
    tags: list[str] | None = None,
    body: str = "",
) -> Node:
    now = datetime.now(timezone.utc)
    return Node(
        frontmatter=NodeFrontmatter(
            id=node_id,
            created=now,
            last_verified=now,
            verification_due=now + timedelta(days=30),
            decay_days=30,
            status="valid",
            node_type="leaf",
            external_sources=[ExternalSource(type="url", ref=source_ref, accessed=now)],
            tags=tags or [],
        ),
        title=title,
        body=body,
    )


def make_synthesis(
    node_id: str = "n_bbb222",
    title: str = "Test Synthesis",
    supported_by: list[str] | None = None,
    tags: list[str] | None = None,
    body: str = "",
) -> Node:
    now = datetime.now(timezone.utc)
    return Node(
        frontmatter=NodeFrontmatter(
            id=node_id,
            created=now,
            last_verified=now,
            verification_due=now + timedelta(days=30),
            decay_days=30,
            status="valid",
            node_type="synthesis",
            supported_by=supported_by or ["n_aaa111"],
            tags=tags or [],
        ),
        title=title,
        body=body,
    )
