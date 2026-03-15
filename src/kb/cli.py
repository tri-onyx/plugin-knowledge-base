from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Annotated, Optional

import typer
from rich import print as rprint
from rich.tree import Tree

from kb.graph import compute_level, get_dependents, traverse, update_reverse_edges
from kb.models import ExternalSource, Node, NodeFrontmatter, generate_node_id
from kb.storage import (
    delete_node_file,
    ensure_directories,
    find_repo_root,
    list_all_node_ids,
    read_all_nodes,
    read_node,
    write_node,
)
from kb.validate import validate_all

app = typer.Typer(help="DAG-based knowledge base CLI tool.")
add_app = typer.Typer(help="Add a new node.")
app.add_typer(add_app, name="add")

NoRepoCheck = Annotated[bool, typer.Option("--no-repo-check", help="Skip git repo check.")]


@add_app.command("leaf")
def add_leaf(
    title: Annotated[str, typer.Option("--title", help="Claim title.")],
    source: Annotated[list[str], typer.Option("--source", help="External source URL/ref.")] = [],
    source_type: Annotated[str, typer.Option("--source-type", help="Source type.")] = "url",
    tags: Annotated[list[str], typer.Option("--tags", help="Tags.")] = [],
    language: Annotated[str, typer.Option("--language", help="Language code.")] = "en",
    body: Annotated[str, typer.Option("--body", help="Body content.")] = "",
    decay_days: Annotated[int, typer.Option("--decay-days", help="Days until verification due.")] = 30,
    no_repo_check: NoRepoCheck = False,
) -> None:
    """Add a leaf node backed by external sources."""
    root = find_repo_root(no_repo_check)
    ensure_directories(root)
    existing = set(list_all_node_ids(root))
    node_id = generate_node_id(existing)
    now = datetime.now(timezone.utc)

    sources = [
        ExternalSource(type=source_type, ref=s, accessed=now)
        for s in source
    ]

    fm = NodeFrontmatter(
        id=node_id,
        created=now,
        last_verified=now,
        verification_due=now + timedelta(days=decay_days),
        decay_days=decay_days,
        status="valid",
        node_type="leaf",
        external_sources=sources,
        tags=tags,
        language=language,
    )
    node = Node(frontmatter=fm, title=title, body=body)
    path = write_node(root, node)
    rprint(f"[green]Created leaf node {node_id}[/green] at {path}")


@add_app.command("synthesis")
def add_synthesis(
    title: Annotated[str, typer.Option("--title", help="Claim title.")],
    supported_by: Annotated[list[str], typer.Option("--supported-by", help="Dependency node IDs.")] = [],
    tags: Annotated[list[str], typer.Option("--tags", help="Tags.")] = [],
    language: Annotated[str, typer.Option("--language", help="Language code.")] = "en",
    body: Annotated[str, typer.Option("--body", help="Body content.")] = "",
    decay_days: Annotated[int, typer.Option("--decay-days", help="Days until verification due.")] = 30,
    no_repo_check: NoRepoCheck = False,
) -> None:
    """Add a synthesis node derived from existing nodes."""
    root = find_repo_root(no_repo_check)
    ensure_directories(root)
    existing_ids = set(list_all_node_ids(root))

    # Validate references
    for dep in supported_by:
        if dep not in existing_ids:
            rprint(f"[red]Error: referenced node {dep} does not exist.[/red]")
            raise typer.Exit(1)

    node_id = generate_node_id(existing_ids)
    now = datetime.now(timezone.utc)

    fm = NodeFrontmatter(
        id=node_id,
        created=now,
        last_verified=now,
        verification_due=now + timedelta(days=decay_days),
        decay_days=decay_days,
        status="valid",
        node_type="synthesis",
        supported_by=list(supported_by),
        tags=tags,
        language=language,
    )
    node = Node(frontmatter=fm, title=title, body=body)
    path = write_node(root, node)

    # Update reverse edges on dependencies
    nodes = read_all_nodes(root)
    update_reverse_edges(nodes)
    for n in nodes.values():
        write_node(root, n)

    rprint(f"[green]Created synthesis node {node_id}[/green] at {path}")


@app.command()
def update(
    node_id: Annotated[str, typer.Argument(help="Node ID to update.")],
    title: Annotated[Optional[str], typer.Option("--title", help="New title.")] = None,
    add_tag: Annotated[list[str], typer.Option("--add-tag", help="Add tag.")] = [],
    remove_tag: Annotated[list[str], typer.Option("--remove-tag", help="Remove tag.")] = [],
    add_supported_by: Annotated[list[str], typer.Option("--add-supported-by", help="Add dependency.")] = [],
    remove_supported_by: Annotated[list[str], typer.Option("--remove-supported-by", help="Remove dependency.")] = [],
    status: Annotated[Optional[str], typer.Option("--status", help="New status.")] = None,
    body: Annotated[Optional[str], typer.Option("--body", help="New body content.")] = None,
    decay_days: Annotated[Optional[int], typer.Option("--decay-days", help="New decay days.")] = None,
    no_repo_check: NoRepoCheck = False,
) -> None:
    """Update an existing node."""
    root = find_repo_root(no_repo_check)
    node = read_node(root, node_id)

    if title is not None:
        node.title = title
    if body is not None:
        node.body = body
    if status is not None:
        node.frontmatter.status = status
    if decay_days is not None:
        node.frontmatter.decay_days = decay_days
        now = datetime.now(timezone.utc)
        node.frontmatter.verification_due = now + timedelta(days=decay_days)

    for t in add_tag:
        if t not in node.frontmatter.tags:
            node.frontmatter.tags.append(t)
    for t in remove_tag:
        if t in node.frontmatter.tags:
            node.frontmatter.tags.remove(t)

    # Validate dependency changes
    existing_ids = set(list_all_node_ids(root))
    for dep in add_supported_by:
        if dep not in existing_ids:
            rprint(f"[red]Error: referenced node {dep} does not exist.[/red]")
            raise typer.Exit(1)
        if dep not in node.frontmatter.supported_by:
            node.frontmatter.supported_by.append(dep)
    for dep in remove_supported_by:
        if dep in node.frontmatter.supported_by:
            node.frontmatter.supported_by.remove(dep)

    # If dependencies changed, might need to switch node_type
    # Re-validate will happen at write time via pydantic
    write_node(root, node)

    # Update reverse edges
    nodes = read_all_nodes(root)
    update_reverse_edges(nodes)
    for n in nodes.values():
        write_node(root, n)

    rprint(f"[green]Updated node {node_id}[/green]")


@app.command()
def delete(
    node_id: Annotated[str, typer.Argument(help="Node ID to delete.")],
    cascade: Annotated[bool, typer.Option("--cascade", help="Delete dependent nodes too.")] = False,
    force: Annotated[bool, typer.Option("--force", help="Skip confirmation.")] = False,
    no_repo_check: NoRepoCheck = False,
) -> None:
    """Delete a node."""
    root = find_repo_root(no_repo_check)
    nodes = read_all_nodes(root)

    if node_id not in nodes:
        rprint(f"[red]Error: node {node_id} not found.[/red]")
        raise typer.Exit(1)

    dependents = get_dependents(nodes, node_id)

    if dependents and not cascade:
        rprint(f"[yellow]Node {node_id} has dependents: {', '.join(dependents)}[/yellow]")
        rprint("[yellow]Use --cascade to delete them too, or remove references first.[/yellow]")
        raise typer.Exit(1)

    to_delete = {node_id} | dependents if cascade else {node_id}

    if not force:
        rprint(f"Will delete: {', '.join(sorted(to_delete))}")
        confirm = typer.confirm("Proceed?")
        if not confirm:
            raise typer.Abort()

    for nid in to_delete:
        delete_node_file(root, nid)
        rprint(f"[red]Deleted {nid}[/red]")

    # Update reverse edges on remaining nodes
    remaining = read_all_nodes(root)
    if remaining:
        update_reverse_edges(remaining)
        for n in remaining.values():
            write_node(root, n)


@app.command()
def show(
    node_id: Annotated[str, typer.Argument(help="Node ID to show.")],
    as_json: Annotated[bool, typer.Option("--json", help="Output as JSON.")] = False,
    no_repo_check: NoRepoCheck = False,
) -> None:
    """Show a node's details."""
    root = find_repo_root(no_repo_check)
    node = read_node(root, node_id)
    nodes = read_all_nodes(root)
    level = compute_level(nodes, node_id)

    if as_json:
        data = node.model_dump(mode="json")
        data["computed_level"] = level
        rprint(json.dumps(data, indent=2, default=str))
    else:
        fm = node.frontmatter
        rprint(f"[bold]{node.title}[/bold]")
        rprint(f"  ID:          {fm.id}")
        rprint(f"  Type:        {fm.node_type}")
        rprint(f"  Level:       {level}")
        rprint(f"  Status:      {fm.status}")
        rprint(f"  Created:     {fm.created}")
        rprint(f"  Verified:    {fm.last_verified}")
        rprint(f"  Due:         {fm.verification_due}")
        rprint(f"  Decay:       {fm.decay_days} days")
        rprint(f"  Tags:        {', '.join(fm.tags) if fm.tags else '(none)'}")
        rprint(f"  Language:    {fm.language}")
        if fm.supported_by:
            rprint(f"  Supported by: {', '.join(fm.supported_by)}")
        if fm.supports:
            rprint(f"  Supports:    {', '.join(fm.supports)}")
        if fm.external_sources:
            rprint("  Sources:")
            for src in fm.external_sources:
                rprint(f"    - [{src.type}] {src.ref}")
        if node.body:
            rprint(f"\n{node.body}")


def _render_tree(tree_data: dict, parent: Tree | None = None) -> Tree:
    label = f"[bold]{tree_data['id']}[/bold] — {tree_data['title']}"
    if parent is None:
        t = Tree(label)
    else:
        t = parent.add(label)
    for child in tree_data.get("children", []):
        _render_tree(child, t)
    return t


@app.command("traverse")
def traverse_cmd(
    node_id: Annotated[str, typer.Argument(help="Starting node ID.")],
    direction: Annotated[str, typer.Option("--direction", help="Traversal direction: up, down, both.")] = "down",
    depth: Annotated[Optional[int], typer.Option("--depth", help="Max traversal depth.")] = None,
    no_repo_check: NoRepoCheck = False,
) -> None:
    """Traverse the DAG from a node."""
    root = find_repo_root(no_repo_check)
    nodes = read_all_nodes(root)
    tree_data = traverse(nodes, node_id, direction=direction, max_depth=depth)
    tree = _render_tree(tree_data)
    rprint(tree)


@app.command()
def validate(
    fix: Annotated[bool, typer.Option("--fix", help="Fix reverse index inconsistencies.")] = False,
    no_repo_check: NoRepoCheck = False,
) -> None:
    """Validate DAG invariants."""
    root = find_repo_root(no_repo_check)
    errors = validate_all(root, fix=fix)
    if errors:
        for err in errors:
            rprint(f"[red]ERROR: {err}[/red]")
        if fix:
            rprint("[yellow]Applied fixes where possible.[/yellow]")
        raise typer.Exit(1)
    else:
        rprint("[green]All checks passed.[/green]")
