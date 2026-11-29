from pathlib import Path

import click

from harness_api import DATABASE_PATH, OperatorAPI

from ..terminal import print_record


@click.command()
@click.argument("name")
@click.option("--mission", help="What the operator is responsible for.")
@click.option(
    "--workspace",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=Path.cwd,
)
def register(name: str, mission: str | None, workspace: Path) -> None:
    """Register NAME under the built-in workspace owner, admin."""
    print_record(
        OperatorAPI(workspace / DATABASE_PATH).register_operator(name, mission=mission)
    )
