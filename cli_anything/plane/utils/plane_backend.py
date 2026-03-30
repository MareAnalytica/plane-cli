"""Plane MCP client wrapper -- communicates with @makeplane/plane-mcp-server via stdio.

Server command:
    npx -y @makeplane/plane-mcp-server

Required environment variables:
    PLANE_API_KEY          -- Plane API key
    PLANE_WORKSPACE_SLUG   -- Workspace slug
    PLANE_BASE_URL         -- Plane instance URL (e.g. http://plane.example.com)

Tool names based on @makeplane/plane-mcp-server v0.1.5 (npm).
"""

import asyncio
import json
import os
import shutil
from typing import Any, Optional
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


_REQUIRED_ENV = {
    "PLANE_API_KEY": "Plane API key (from workspace settings)",
    "PLANE_WORKSPACE_SLUG": "Workspace slug (e.g. liquid-metal)",
    "PLANE_API_HOST_URL": "Plane instance URL (e.g. https://plane.example.com)",
}


def _build_env() -> dict[str, str]:
    env = dict(os.environ)
    # Node.js needs NODE_EXTRA_CA_CERTS for self-signed/internal CAs
    cert_path = "/etc/ssl/certs/ca-certificates.crt"
    if "NODE_EXTRA_CA_CERTS" not in env and os.path.exists(cert_path):
        env["NODE_EXTRA_CA_CERTS"] = cert_path
    return env


def is_available() -> tuple[bool, str]:
    if not shutil.which("npx"):
        return False, "npx not found. Install Node.js."

    missing = []
    for var, desc in _REQUIRED_ENV.items():
        if not os.environ.get(var):
            missing.append(f"  {var} -- {desc}")

    if missing:
        return (
            False,
            "Missing required environment variables:\n" + "\n".join(missing),
        )

    return True, "Plane MCP server prerequisites available"


async def _call_tool(tool_name: str, arguments: dict) -> Any:
    server_params = StdioServerParameters(
        command="npx",
        args=["-y", "@makeplane/plane-mcp-server"],
        env=_build_env(),
    )

    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool_name, arguments)
                return result
    except Exception as e:
        raise RuntimeError(
            f"Plane MCP call failed: {e}\n"
            f"Ensure PLANE_API_KEY, PLANE_WORKSPACE_SLUG, and PLANE_API_HOST_URL are set."
        ) from e


def _extract(result) -> Any:
    if result is None:
        return None
    if hasattr(result, "content"):
        contents = result.content
        if not contents:
            return None
        texts = [item.text for item in contents if hasattr(item, "text")]
        if len(texts) == 1:
            try:
                return json.loads(texts[0])
            except (json.JSONDecodeError, TypeError):
                return texts[0]
        return texts if texts else str(result)
    return result


# -- Projects ----------------------------------------------------------------

def list_projects() -> Any:
    return _extract(asyncio.run(_call_tool("get_projects", {})))

def create_project(name: str, identifier: str) -> Any:
    return _extract(asyncio.run(_call_tool("create_project", {"name": name, "identifier": identifier})))


# -- Work Items (Issues) ----------------------------------------------------

def list_work_items(project_id: str) -> Any:
    return _extract(asyncio.run(_call_tool("list_project_issues", {"project_id": project_id})))

def create_work_item(project_id: str, name: str, **kwargs) -> Any:
    issue_data = {"name": name}
    issue_data.update(kwargs)
    return _extract(asyncio.run(_call_tool("create_issue", {"project_id": project_id, "issue_data": issue_data})))

def get_work_item(project_identifier: str, issue_identifier: str) -> Any:
    return _extract(asyncio.run(_call_tool("get_issue_using_readable_identifier", {
        "project_identifier": project_identifier,
        "issue_identifier": issue_identifier,
    })))

def update_work_item(project_id: str, issue_id: str, **kwargs) -> Any:
    return _extract(asyncio.run(_call_tool("update_issue", {
        "project_id": project_id,
        "issue_id": issue_id,
        "issue_data": kwargs,
    })))


# -- States ------------------------------------------------------------------

def list_states(project_id: str) -> Any:
    return _extract(asyncio.run(_call_tool("list_states", {"project_id": project_id})))

def create_state(project_id: str, state_data: dict) -> Any:
    return _extract(asyncio.run(_call_tool("create_state", {"project_id": project_id, "state_data": state_data})))


# -- Labels ------------------------------------------------------------------

def list_labels(project_id: str) -> Any:
    return _extract(asyncio.run(_call_tool("list_labels", {"project_id": project_id})))

def create_label(project_id: str, label_data: dict) -> Any:
    return _extract(asyncio.run(_call_tool("create_label", {"project_id": project_id, "label_data": label_data})))


# -- Cycles ------------------------------------------------------------------

def list_cycles(project_id: str) -> Any:
    return _extract(asyncio.run(_call_tool("list_cycles", {"project_id": project_id})))

def create_cycle(project_id: str, cycle_data: dict) -> Any:
    return _extract(asyncio.run(_call_tool("create_cycle", {"project_id": project_id, "cycle_data": cycle_data})))

def add_to_cycle(project_id: str, cycle_id: str, issues: list[str]) -> Any:
    return _extract(asyncio.run(_call_tool("add_cycle_issues", {"project_id": project_id, "cycle_id": cycle_id, "issues": issues})))

def list_cycle_issues(project_id: str, cycle_id: str) -> Any:
    return _extract(asyncio.run(_call_tool("list_cycle_issues", {"project_id": project_id, "cycle_id": cycle_id})))


# -- Modules -----------------------------------------------------------------

def list_modules(project_id: str) -> Any:
    return _extract(asyncio.run(_call_tool("list_modules", {"project_id": project_id})))

def create_module(project_id: str, module_data: dict) -> Any:
    return _extract(asyncio.run(_call_tool("create_module", {"project_id": project_id, "module_data": module_data})))

def add_to_module(project_id: str, module_id: str, issues: list[str]) -> Any:
    return _extract(asyncio.run(_call_tool("add_module_issues", {"project_id": project_id, "module_id": module_id, "issues": issues})))

def list_module_issues(project_id: str, module_id: str) -> Any:
    return _extract(asyncio.run(_call_tool("list_module_issues", {"project_id": project_id, "module_id": module_id})))


# -- Comments ----------------------------------------------------------------

def list_comments(project_id: str, issue_id: str) -> Any:
    return _extract(asyncio.run(_call_tool("get_issue_comments", {"project_id": project_id, "issue_id": issue_id})))

def create_comment(project_id: str, issue_id: str, comment_html: str) -> Any:
    return _extract(asyncio.run(_call_tool("add_issue_comment", {"project_id": project_id, "issue_id": issue_id, "comment_html": comment_html})))


# -- Worklogs ----------------------------------------------------------------

def list_worklogs(project_id: str, issue_id: str) -> Any:
    return _extract(asyncio.run(_call_tool("get_issue_worklogs", {"project_id": project_id, "issue_id": issue_id})))

def get_total_worklogs(project_id: str) -> Any:
    return _extract(asyncio.run(_call_tool("get_total_worklogs", {"project_id": project_id})))

def create_worklog(project_id: str, issue_id: str, duration: int, description: str = "") -> Any:
    worklog_data = {"duration": duration}
    if description:
        worklog_data["description"] = description
    return _extract(asyncio.run(_call_tool("create_worklog", {
        "project_id": project_id,
        "issue_id": issue_id,
        "worklog_data": worklog_data,
    })))


# -- Issue Types -------------------------------------------------------------

def list_issue_types(project_id: str) -> Any:
    return _extract(asyncio.run(_call_tool("list_issue_types", {"project_id": project_id})))


# -- Members -----------------------------------------------------------------

def get_workspace_members() -> Any:
    return _extract(asyncio.run(_call_tool("get_workspace_members", {})))


# -- User --------------------------------------------------------------------

def get_me() -> Any:
    return _extract(asyncio.run(_call_tool("get_user", {})))
