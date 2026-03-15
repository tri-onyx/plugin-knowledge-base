from __future__ import annotations

from pathlib import Path

import frontmatter

from kb.models import ExternalSource, Node, NodeFrontmatter


def find_repo_root(no_repo_check: bool = False) -> Path:
    if no_repo_check:
        return Path.cwd()
    current = Path.cwd()
    for parent in [current, *current.parents]:
        if (parent / ".git").exists():
            return parent
    raise SystemExit("Not inside a git repository. Use --no-repo-check to override.")


def ensure_directories(root: Path) -> None:
    (root / "nodes").mkdir(exist_ok=True)


def _node_path(root: Path, node_id: str) -> Path:
    return root / "nodes" / f"{node_id}.md"


def read_node(root: Path, node_id: str) -> Node:
    path = _node_path(root, node_id)
    if not path.exists():
        raise FileNotFoundError(f"Node {node_id} not found at {path}")
    post = frontmatter.load(str(path))
    meta = dict(post.metadata)
    # Parse external_sources from dicts
    if "external_sources" in meta:
        meta["external_sources"] = [
            ExternalSource(**s) if isinstance(s, dict) else s
            for s in meta["external_sources"]
        ]
    fm = NodeFrontmatter(**meta)
    # Split title from body: first line starting with # is the title
    content = post.content
    lines = content.split("\n")
    title = ""
    body_lines = []
    found_title = False
    for line in lines:
        if not found_title and line.startswith("# "):
            title = line[2:].strip()
            found_title = True
        else:
            body_lines.append(line)
    body = "\n".join(body_lines).strip()
    return Node(frontmatter=fm, title=title, body=body)


def write_node(root: Path, node: Node) -> Path:
    ensure_directories(root)
    path = _node_path(root, node.frontmatter.id)
    meta = node.frontmatter.model_dump(mode="json")
    # Remove empty optional fields for cleaner output
    if not meta.get("query_origin"):
        meta.pop("query_origin", None)
    content_parts = [f"# {node.title}"]
    if node.body:
        content_parts.append("")
        content_parts.append(node.body)
    content = "\n".join(content_parts)
    post = frontmatter.Post(content, **meta)
    path.write_text(frontmatter.dumps(post) + "\n")
    return path


def delete_node_file(root: Path, node_id: str) -> None:
    path = _node_path(root, node_id)
    if not path.exists():
        raise FileNotFoundError(f"Node {node_id} not found at {path}")
    path.unlink()


def list_all_node_ids(root: Path) -> list[str]:
    nodes_dir = root / "nodes"
    if not nodes_dir.exists():
        return []
    return [p.stem for p in sorted(nodes_dir.glob("n_*.md"))]


def read_all_nodes(root: Path) -> dict[str, Node]:
    nodes = {}
    for node_id in list_all_node_ids(root):
        nodes[node_id] = read_node(root, node_id)
    return nodes
