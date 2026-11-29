from pathlib import Path

import click

from ..codex import ask_codex
from ..terminal import read_message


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
    "--launch-config",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="Owner-prepared launch configuration JSON.",
)
@click.option(
    "--workspace",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=Path.cwd,
)
def ask(
    message: str | None,
    trace_file: Path | None,
    launch_config: Path | None,
    workspace: Path,
    operator_name: str | None,
) -> None:
    """Review goals with Codex; select NAME with --operator to authorize writes."""
    click.get_current_context().exit(
        ask_codex(
            read_message(message, "Ask operator: "),
            trace_file,
            workspace=workspace,
            operator_name=operator_name,
            launch_config=launch_config,
        )
    )
