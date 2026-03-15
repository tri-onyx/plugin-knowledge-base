from __future__ import annotations

import pytest
from pydantic import ValidationError

from kb.models import ExternalSource, NodeFrontmatter, generate_node_id
from tests.conftest import make_leaf, make_synthesis


def test_leaf_valid():
    node = make_leaf()
    assert node.frontmatter.node_type == "leaf"
    assert len(node.frontmatter.external_sources) == 1


def test_leaf_rejects_supported_by():
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError, match="must not have supported_by"):
        NodeFrontmatter(
            id="n_test",
            created=now,
            last_verified=now,
            verification_due=now + timedelta(days=30),
            node_type="leaf",
            supported_by=["n_other"],
            external_sources=[ExternalSource(type="url", ref="https://example.com")],
        )


def test_leaf_requires_sources():
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError, match="at least one external source"):
        NodeFrontmatter(
            id="n_test",
            created=now,
            last_verified=now,
            verification_due=now + timedelta(days=30),
            node_type="leaf",
            external_sources=[],
        )


def test_synthesis_valid():
    node = make_synthesis()
    assert node.frontmatter.node_type == "synthesis"
    assert len(node.frontmatter.supported_by) == 1


def test_synthesis_rejects_sources():
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError, match="must not have external sources"):
        NodeFrontmatter(
            id="n_test",
            created=now,
            last_verified=now,
            verification_due=now + timedelta(days=30),
            node_type="synthesis",
            supported_by=["n_aaa111"],
            external_sources=[ExternalSource(type="url", ref="https://example.com")],
        )


def test_synthesis_requires_supported_by():
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError, match="at least one supported_by"):
        NodeFrontmatter(
            id="n_test",
            created=now,
            last_verified=now,
            verification_due=now + timedelta(days=30),
            node_type="synthesis",
            supported_by=[],
        )


def test_generate_node_id():
    nid = generate_node_id()
    assert nid.startswith("n_")
    assert len(nid) == 8  # n_ + 6 hex chars


def test_generate_node_id_avoids_existing():
    existing = {f"n_{i:06x}" for i in range(100)}
    nid = generate_node_id(existing)
    assert nid not in existing
