from pathlib import Path
from typing import TypedDict

import click

from ..codex import ask_codex
from ..terminal import POSITIVE_INTEGER, read_message


class _LaunchOptions(TypedDict, total=False):
    launch_grant_id: int | None
    launch_config: Path | None
    workspace: Path | None
    operator_name: str


@click.command()
@click.argument("message", required=False)
@click.option(
    "--operator", "operator_name", help="Use an active registered workspace operator."
)
@click.option(
    "--trace-file",
    type=click.Path(path_type=Path),
    help="Save Codex JSON events to a new file.",
)
@click.option(
    "--completion-grant",
    type=POSITIVE_INTEGER,
    help="Bind this session to a particular subgoal completion grant.",
)
@click.option(
    "--definition-grant",
    type=POSITIVE_INTEGER,
    help="Bind this session to top-level creation, subgoal creation or revision.",
)
@click.option(
    "--launch-grant", type=POSITIVE_INTEGER, help="Bind the exact attempt launch grant."
)
@click.option(
    "--launch-config",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="Owner-prepared launch configuration JSON.",
)
@click.option(
    "--workspace", type=click.Path(exists=True, file_okay=False, path_type=Path)
)
def ask(
    message: str | None,
    trace_file: Path | None,
    completion_grant: int | None,
    definition_grant: int | None,
    launch_grant: int | None,
    launch_config: Path | None,
    workspace: Path | None,
    operator_name: str | None,
) -> None:
    """Review goals with Codex."""
    if (
        sum(
            value is not None
            for value in (
                completion_grant,
                definition_grant,
                launch_grant,
                operator_name,
            )
        )
        > 1
    ):
        raise click.UsageError(
            "Choose one operator name or one grant for this session."
        )
    if launch_grant is not None and launch_config is None:
        raise click.UsageError("--launch-grant requires --launch-config.")
    options: _LaunchOptions = {}
    if operator_name is not None:
        options["operator_name"] = operator_name
    if launch_grant is not None or launch_config is not None:
        options.update(launch_grant_id=launch_grant, launch_config=launch_config)
    if workspace is not None:
        options["workspace"] = workspace
    click.get_current_context().exit(
        ask_codex(
            read_message(message, "Ask operator: "),
            trace_file,
            completion_grant_id=completion_grant,
            definition_grant_id=definition_grant,
            **options,
        )
    )
