"""A generic local client of the shipped operator MCP server."""

import asyncio
import json
import sys
from datetime import timedelta
from pathlib import Path
from typing import Any

import click
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from harness_mcp.startup import operator_mcp_arguments

from ..terminal import print_record


async def _call(
    workspace: Path,
    operator_name: str,
    tool: str | None,
    arguments: dict[str, Any],
    launch_config: Path | None,
) -> object:
    parameters = StdioServerParameters(
        command=sys.executable,
        args=operator_mcp_arguments(
            workspace=workspace,
            operator_name=operator_name,
            launch_config=launch_config,
        ),
    )
    async with (
        stdio_client(parameters) as (reader, writer),
        ClientSession(reader, writer, timedelta(seconds=60)) as session,
    ):
        await session.initialize()
        if tool is None:
            return (await session.list_tools()).model_dump(
                mode="json", by_alias=True, exclude_none=True
            )
        result = await session.call_tool(tool, arguments)
        if result.isError:
            details = "; ".join(
                item.text for item in result.content if item.type == "text"
            )
            raise click.ClickException(details or "MCP tool failed.")
        if result.structuredContent is not None:
            return result.structuredContent
        return result.model_dump(mode="json", by_alias=True, exclude_none=True)


def _diagnostic(error: BaseException) -> str:
    if isinstance(error, BaseExceptionGroup):
        return "; ".join(_diagnostic(child) for child in error.exceptions)
    return str(error) or type(error).__name__


@click.command()
@click.argument("tool", required=False)
@click.option(
    "--operator",
    "operator_name",
    required=True,
    help="Active registered workspace operator.",
)
@click.option(
    "--list",
    "list_tools",
    is_flag=True,
    help="Discover tool names and input schemas from MCP.",
)
@click.option(
    "--json", "json_arguments", help="Tool arguments as a JSON object; defaults to {}."
)
@click.option(
    "--workspace",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=Path.cwd,
)
@click.option(
    "--launch-config",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="Owner-prepared launch configuration JSON.",
)
def call(
    tool: str | None,
    operator_name: str,
    list_tools: bool,
    json_arguments: str | None,
    workspace: Path,
    launch_config: Path | None,
) -> None:
    """Invoke one operator MCP TOOL without starting an AI session."""
    if list_tools == (tool is not None) or (list_tools and json_arguments is not None):
        raise click.UsageError("Choose either --list or one TOOL with optional --json.")
    try:
        arguments = json.loads(json_arguments) if json_arguments is not None else {}
    except ValueError as error:
        raise click.BadParameter(
            "Expected a JSON object.", param_hint="--json"
        ) from error
    if not isinstance(arguments, dict):
        raise click.BadParameter("Expected a JSON object.", param_hint="--json")
    try:
        result = asyncio.run(
            _call(workspace, operator_name, tool, arguments, launch_config)
        )
    except Exception as error:
        raise click.ClickException(_diagnostic(error)) from error
    print_record(result)
