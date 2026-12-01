"""Non-secret capabilities observed from one pinned worker image."""

import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal, TypedDict

from .models.launch import LaunchPreparationError


class ModelOption(TypedDict):
    id: str
    efforts: list[str]


class ModelEffort(TypedDict):
    model: str
    effort: str


class WorkerSelection(ModelEffort):
    worker: Literal["kiro", "codex"]


def _identifier(value: object) -> bool:
    return (
        isinstance(value, str)
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", value) is not None
    )


@dataclass(frozen=True)
class WorkerOptions:
    worker: Literal["kiro", "codex"]
    image: str
    source: str
    observed_at: str
    models: list[ModelOption]
    defaults: ModelEffort

    def __post_init__(self) -> None:
        try:
            if (
                self.worker not in ("kiro", "codex")
                or not isinstance(self.image, str)
                or not re.fullmatch(r"(?:[^\s]+@)?sha256:[0-9a-f]{64}", self.image)
                or not isinstance(self.source, str)
                or not re.fullmatch(
                    r"[A-Za-z0-9][A-Za-z0-9 ._:/()+-]{0,199}", self.source
                )
                or not isinstance(self.observed_at, str)
                or not isinstance(self.models, list)
                or not self.models
                or not isinstance(self.defaults, dict)
                or self.defaults.keys() != {"model", "effort"}
            ):
                raise ValueError
            datetime.fromisoformat(self.observed_at)
            names = set()
            for model in self.models:
                if (
                    not isinstance(model, dict)
                    or model.keys() != {"id", "efforts"}
                    or not _identifier(model["id"])
                    or model["id"] in names
                    or not isinstance(model["efforts"], list)
                    or not model["efforts"]
                    or not all(_identifier(effort) for effort in model["efforts"])
                    or len(set(model["efforts"])) != len(model["efforts"])
                ):
                    raise ValueError
                names.add(model["id"])
            self.select(model=self.defaults["model"], effort=self.defaults["effort"])
        except (TypeError, ValueError, KeyError) as error:
            raise LaunchPreparationError(
                "Worker options are invalid. Check .harness/worker-options.json or rerun make setup."
            ) from error

    def select(
        self,
        worker: str | None = None,
        model: str | None = None,
        effort: str | None = None,
    ) -> WorkerSelection:
        if worker is not None and worker != self.worker:
            raise LaunchPreparationError(
                "The configured worker image does not support that worker."
            )
        if (model is None) != (effort is None):
            raise LaunchPreparationError(
                "Supply model and effort together, or omit both to use workspace defaults."
            )
        if model is None:
            model, effort = self.defaults["model"], self.defaults["effort"]
        if not any(
            entry["id"] == model and effort in entry["efforts"] for entry in self.models
        ):
            raise LaunchPreparationError(
                "Unsupported model and effort for the configured worker. Read get_worker_options."
            )
        return WorkerSelection(worker=self.worker, model=model, effort=effort)

    @classmethod
    def read(cls, path: Path, worker: str, image: str | None = None) -> WorkerOptions:
        """Omit image only when recovering preferences for a setup refresh."""
        try:
            options = cls(**json.loads(path.read_text()))
            if options.worker != worker or (
                image is not None and options.image != image
            ):
                raise ValueError
            return options
        except (OSError, TypeError, ValueError) as error:
            raise LaunchPreparationError(
                "Worker options are unavailable or do not match the configured image. Check .harness/worker-options.json or rerun make setup."
            ) from error


class WorkerOptionsResult(TypedDict):
    status: Literal["available", "unavailable"]
    options: WorkerOptions | None
    message: str | None
