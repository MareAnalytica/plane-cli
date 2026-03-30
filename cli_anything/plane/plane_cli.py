#!/usr/bin/env python3
"""plane-cli -- A command-line interface for Plane project management via MCP.

Usage:
    plane-cli projects                          # list projects
    plane-cli members                           # workspace members
    plane-cli items list PROJECT_ID             # list work items
    plane-cli items create PROJECT_ID "Fix X"   # create work item
    plane-cli items get PROJ-123                # get by readable ID
    plane-cli states PROJECT_ID                 # list states
    plane-cli labels PROJECT_ID                 # list labels
    plane-cli me                                # current user
    plane-cli --json projects                   # JSON output
    plane-cli                                   # interactive REPL
"""

import sys
import json
import shlex
import click
from typing import Optional

from cli_anything.plane.core.session import Session
from cli_anything.plane.utils import plane_backend as backend

_session: Optional[Session] = None
_json_output = False
_repl_mode = False


def get_session() -> Session:
    global _session
    if _session is None:
        _session = Session()
    return _session


def output(data, message: str = ""):
    if _json_output:
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except (json.JSONDecodeError, TypeError):
                data = {"result": data}
        click.echo(json.dumps(data, indent=2, default=str))
    else:
        if message:
            click.echo(message)
        if isinstance(data, dict):
            _print_dict(data)
        elif isinstance(data, list):
            _print_list(data)
        elif data is not None:
            click.echo(str(data))


def _print_dict(d: dict, indent: int = 0):
    prefix = "  " * indent
    for k, v in d.items():
        if isinstance(v, dict):
            click.echo(f"{prefix}{k}:")
            _print_dict(v, indent + 1)
        elif isinstance(v, list):
            click.echo(f"{prefix}{k}:")
            _print_list(v, indent + 1)
        else:
            click.echo(f"{prefix}{k}: {v}")


def _print_list(items: list, indent: int = 0):
    prefix = "  " * indent
    for i, item in enumerate(items):
        if isinstance(item, dict):
            click.echo(f"{prefix}[{i}]")
            _print_dict(item, indent + 1)
        else:
            click.echo(f"{prefix}- {item}")


def handle_error(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except RuntimeError as e:
            if _json_output:
                click.echo(json.dumps({"error": str(e), "type": "runtime_error"}))
            else:
                click.echo(f"Error: {e}", err=True)
            if not _repl_mode:
                sys.exit(1)
        except (ValueError, IndexError) as e:
            if _json_output:
                click.echo(json.dumps({"error": str(e), "type": type(e).__name__}))
            else:
                click.echo(f"Error: {e}", err=True)
            if not _repl_mode:
                sys.exit(1)
    wrapper.__name__ = func.__name__
    wrapper.__doc__ = func.__doc__
    return wrapper


# -- Main CLI Group ----------------------------------------------------------

@click.group(invoke_without_command=True)
@click.option("--json", "use_json", is_flag=True, help="Output as JSON")
@click.pass_context
def cli(ctx, use_json):
    """plane-cli -- Plane project management via MCP server.

    Run without a subcommand to enter interactive REPL mode.
    """
    global _json_output, _session
    _json_output = use_json

    _session = get_session()

    ctx.ensure_object(dict)
    ctx.obj["session"] = _session

    if ctx.invoked_subcommand is None:
        ctx.invoke(repl)


# -- Top-level commands ------------------------------------------------------

@cli.command("projects")
@handle_error
def cmd_projects():
    """List all projects in the workspace."""
    result = backend.list_projects()
    get_session().last_result = result
    output(result)


@cli.command("me")
@handle_error
def cmd_me():
    """Show current authenticated user."""
    result = backend.get_me()
    get_session().last_result = result
    output(result)


@cli.command("members")
@handle_error
def cmd_members():
    """List workspace members."""
    result = backend.get_workspace_members()
    get_session().last_result = result
    output(result)


@cli.command("states")
@click.argument("project_id")
@handle_error
def cmd_states(project_id):
    """List states for a project."""
    result = backend.list_states(project_id)
    get_session().last_result = result
    output(result)


@cli.command("labels")
@click.argument("project_id")
@handle_error
def cmd_labels(project_id):
    """List labels for a project."""
    result = backend.list_labels(project_id)
    get_session().last_result = result
    output(result)


@cli.command("types")
@click.argument("project_id")
@handle_error
def cmd_types(project_id):
    """List issue types for a project."""
    result = backend.list_issue_types(project_id)
    get_session().last_result = result
    output(result)


# -- Work Items subgroup -----------------------------------------------------

@cli.group("items")
def items_group():
    """Work item operations."""
    pass


@items_group.command("list")
@click.argument("project_id")
@handle_error
def items_list(project_id):
    """List work items in a project."""
    result = backend.list_work_items(project_id)
    get_session().last_result = result
    output(result)


@items_group.command("create")
@click.argument("project_id")
@click.argument("name")
@click.option("--priority", default=None, help="none|urgent|high|medium|low")
@click.option("--state", "state_id", default=None, help="State ID")
@click.option("--assignee", "assignees", multiple=True, help="Assignee user ID (repeatable)")
@click.option("--label", "labels", multiple=True, help="Label ID (repeatable)")
@click.option("--description", "desc", default=None, help="Description HTML")
@click.option("--start-date", default=None, help="Start date YYYY-MM-DD")
@click.option("--target-date", default=None, help="Target date YYYY-MM-DD")
@click.option("--parent", default=None, help="Parent work item ID")
@handle_error
def items_create(project_id, name, priority, state_id, assignees, labels, desc,
                 start_date, target_date, parent):
    """Create a work item."""
    kwargs = {}
    if priority:
        kwargs["priority"] = priority
    if state_id:
        kwargs["state"] = state_id
    if assignees:
        kwargs["assignees"] = list(assignees)
    if labels:
        kwargs["labels"] = list(labels)
    if desc:
        kwargs["description_html"] = desc
    if start_date:
        kwargs["start_date"] = start_date
    if target_date:
        kwargs["target_date"] = target_date
    if parent:
        kwargs["parent"] = parent
    result = backend.create_work_item(project_id, name, **kwargs)
    get_session().last_result = result
    output(result, "Work item created")


@items_group.command("get")
@click.argument("identifier")
@handle_error
def items_get(identifier):
    """Get a work item by readable identifier (e.g. PROJ-123)."""
    if "-" not in identifier:
        raise click.BadParameter("Use readable format like PROJ-123")
    parts = identifier.rsplit("-", 1)
    result = backend.get_work_item(parts[0], parts[1])
    get_session().last_result = result
    output(result)


@items_group.command("update")
@click.argument("project_id")
@click.argument("issue_id")
@click.option("--name", default=None, help="New name")
@click.option("--priority", default=None, help="none|urgent|high|medium|low")
@click.option("--state", "state_id", default=None, help="State ID")
@click.option("--assignee", "assignees", multiple=True, help="Assignee user ID")
@click.option("--label", "labels", multiple=True, help="Label ID")
@click.option("--description", "desc", default=None, help="Description HTML")
@click.option("--start-date", default=None, help="Start date YYYY-MM-DD")
@click.option("--target-date", default=None, help="Target date YYYY-MM-DD")
@handle_error
def items_update(project_id, issue_id, name, priority, state_id, assignees,
                 labels, desc, start_date, target_date):
    """Update a work item."""
    kwargs = {}
    if name:
        kwargs["name"] = name
    if priority:
        kwargs["priority"] = priority
    if state_id:
        kwargs["state"] = state_id
    if assignees:
        kwargs["assignees"] = list(assignees)
    if labels:
        kwargs["labels"] = list(labels)
    if desc:
        kwargs["description_html"] = desc
    if start_date:
        kwargs["start_date"] = start_date
    if target_date:
        kwargs["target_date"] = target_date
    result = backend.update_work_item(project_id, issue_id, **kwargs)
    get_session().last_result = result
    output(result, "Work item updated")


# -- Cycles subgroup --------------------------------------------------------

@cli.group("cycles")
def cycles_group():
    """Cycle operations."""
    pass


@cycles_group.command("list")
@click.argument("project_id")
@handle_error
def cycles_list(project_id):
    """List cycles in a project."""
    result = backend.list_cycles(project_id)
    get_session().last_result = result
    output(result)


@cycles_group.command("create")
@click.argument("project_id")
@click.argument("name")
@click.option("--start-date", default=None, help="Start date YYYY-MM-DD")
@click.option("--end-date", default=None, help="End date YYYY-MM-DD")
@click.option("--description", default=None, help="Description")
@handle_error
def cycles_create(project_id, name, start_date, end_date, description):
    """Create a cycle."""
    cycle_data = {"name": name}
    if start_date:
        cycle_data["start_date"] = start_date
    if end_date:
        cycle_data["end_date"] = end_date
    if description:
        cycle_data["description"] = description
    result = backend.create_cycle(project_id, cycle_data)
    get_session().last_result = result
    output(result, "Cycle created")


@cycles_group.command("add")
@click.argument("project_id")
@click.argument("cycle_id")
@click.argument("issue_ids", nargs=-1, required=True)
@handle_error
def cycles_add(project_id, cycle_id, issue_ids):
    """Add work items to a cycle."""
    result = backend.add_to_cycle(project_id, cycle_id, list(issue_ids))
    get_session().last_result = result
    output(result, "Work items added to cycle")


@cycles_group.command("issues")
@click.argument("project_id")
@click.argument("cycle_id")
@handle_error
def cycles_issues(project_id, cycle_id):
    """List work items in a cycle."""
    result = backend.list_cycle_issues(project_id, cycle_id)
    get_session().last_result = result
    output(result)


# -- Modules subgroup -------------------------------------------------------

@cli.group("modules")
def modules_group():
    """Module operations."""
    pass


@modules_group.command("list")
@click.argument("project_id")
@handle_error
def modules_list(project_id):
    """List modules in a project."""
    result = backend.list_modules(project_id)
    get_session().last_result = result
    output(result)


@modules_group.command("create")
@click.argument("project_id")
@click.argument("name")
@click.option("--status", default=None, help="backlog|planned|in-progress|paused|completed|cancelled")
@click.option("--start-date", default=None)
@click.option("--target-date", default=None)
@click.option("--description", default=None)
@handle_error
def modules_create(project_id, name, status, start_date, target_date, description):
    """Create a module."""
    module_data = {"name": name}
    if status:
        module_data["status"] = status
    if start_date:
        module_data["start_date"] = start_date
    if target_date:
        module_data["target_date"] = target_date
    if description:
        module_data["description"] = description
    result = backend.create_module(project_id, module_data)
    get_session().last_result = result
    output(result, "Module created")


# -- Comments subgroup -------------------------------------------------------

@cli.group("comments")
def comments_group():
    """Work item comment operations."""
    pass


@comments_group.command("list")
@click.argument("project_id")
@click.argument("issue_id")
@handle_error
def comments_list(project_id, issue_id):
    """List comments on a work item."""
    result = backend.list_comments(project_id, issue_id)
    get_session().last_result = result
    output(result)


@comments_group.command("create")
@click.argument("project_id")
@click.argument("issue_id")
@click.argument("text")
@handle_error
def comments_create(project_id, issue_id, text):
    """Add a comment to a work item. Text is treated as HTML."""
    html = text if text.startswith("<") else f"<p>{text}</p>"
    result = backend.create_comment(project_id, issue_id, html)
    get_session().last_result = result
    output(result, "Comment added")


# -- Worklogs subgroup -------------------------------------------------------

@cli.group("worklogs")
def worklogs_group():
    """Time tracking operations."""
    pass


@worklogs_group.command("list")
@click.argument("project_id")
@click.argument("issue_id")
@handle_error
def worklogs_list(project_id, issue_id):
    """List worklogs for a work item."""
    result = backend.list_worklogs(project_id, issue_id)
    get_session().last_result = result
    output(result)


@worklogs_group.command("total")
@click.argument("project_id")
@handle_error
def worklogs_total(project_id):
    """Get total worklogs for a project."""
    result = backend.get_total_worklogs(project_id)
    get_session().last_result = result
    output(result)


@worklogs_group.command("create")
@click.argument("project_id")
@click.argument("issue_id")
@click.argument("duration", type=int)
@click.option("--description", default="", help="Description of work done")
@handle_error
def worklogs_create(project_id, issue_id, duration, description):
    """Log time on a work item. Duration in minutes."""
    result = backend.create_worklog(project_id, issue_id, duration, description)
    get_session().last_result = result
    output(result, "Worklog created")


# -- Session -----------------------------------------------------------------

@cli.group("session")
def session_group():
    """Session management."""
    pass


@session_group.command("status")
@handle_error
def session_status():
    """Show current configuration."""
    sess = get_session()
    output(sess.status())


# -- REPL --------------------------------------------------------------------

@cli.command()
@handle_error
def repl():
    """Start interactive REPL session."""
    from cli_anything.plane.utils.repl_skin import ReplSkin

    global _repl_mode
    _repl_mode = True

    skin = ReplSkin("plane", version="1.0.0")
    skin.print_banner()

    pt_session = skin.create_prompt_session()

    _repl_commands = {
        "projects":     "List all projects",
        "me":           "Show current user",
        "members":      "List workspace members",
        "states":       "<pid> -- List states",
        "labels":       "<pid> -- List labels",
        "types":        "<pid> -- List issue types",
        "items":        "list|create|get|update",
        "cycles":       "list|create|add|issues",
        "modules":      "list|create",
        "comments":     "list|create",
        "worklogs":     "list|total|create",
        "session":      "status",
        "help":         "Show this help",
        "quit":         "Exit REPL",
    }

    while True:
        try:
            sess = get_session()
            context = sess.workspace_slug or "(no workspace)"

            line = skin.get_input(pt_session, context=context)
            if not line:
                continue
            if line.lower() in ("quit", "exit", "q"):
                skin.print_goodbye()
                break
            if line.lower() == "help":
                skin.help(_repl_commands)
                continue

            try:
                args = shlex.split(line)
            except ValueError:
                args = line.split()
            try:
                cli.main(args, standalone_mode=False)
            except SystemExit:
                pass
            except click.exceptions.UsageError as e:
                skin.warning(f"Usage error: {e}")
            except Exception as e:
                skin.error(f"{e}")

        except (EOFError, KeyboardInterrupt):
            skin.print_goodbye()
            break

    _repl_mode = False


# -- Entry Point -------------------------------------------------------------

def main():
    cli()


if __name__ == "__main__":
    main()
