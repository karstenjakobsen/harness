import sys

import click

from harness_api import (
    AccountConflictError,
    AccountNotFoundError,
    AccountValidationError,
    GoalConflictError,
    GoalNotFoundError,
    GoalValidationError,
    LaunchPreparationError,
    RunNotFoundError,
    SkillCatalogError,
    WorkAuthorizationError,
    WorkConflictError,
    WorkNotFoundError,
    WorkspaceStorageError,
    WorkValidationError,
)

from .codex import ask_codex as ask_codex
from .commands.ask import ask
from .commands.call import call
from .commands.register import register
from .commands.setup import setup


@click.group(commands=[register, ask, call, setup])
def cli() -> None:
    """Manage local Harness workspaces and operator sessions."""


def main() -> int:
    try:
        return cli.main(standalone_mode=False) or 0
    except click.ClickException as error:
        error.show()
        return error.exit_code
    except (
        AccountConflictError,
        AccountNotFoundError,
        AccountValidationError,
        GoalConflictError,
        GoalNotFoundError,
        GoalValidationError,
        LaunchPreparationError,
        RunNotFoundError,
        SkillCatalogError,
        WorkspaceStorageError,
        WorkConflictError,
        WorkNotFoundError,
        WorkAuthorizationError,
        WorkValidationError,
    ) as error:
        click.echo(f"operator: {error}", err=True)
        return 1
    except OSError as error:
        if isinstance(error, FileNotFoundError) and error.filename == "codex":
            click.echo(
                "operator: Install the Codex CLI and add 'codex' to PATH.", err=True
            )
            return 127
        print(f"operator: {error}", file=sys.stderr)
        return 1
    except click.Abort:
        return 130
