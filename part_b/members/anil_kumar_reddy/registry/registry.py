from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from jinja2 import Template


@dataclass
class PromptRecord:
    id: str
    version: str
    owner: str
    description: str
    task_type: str
    input_schema: str
    output_schema: str
    template: str
    model_variants: dict[str, Any]
    default_params: dict[str, Any]
    changelog: list[Any]
    created_at: str
    path: Path

    def render(self, variables: dict[str, Any]) -> str:
        return Template(self.template).render(**variables)


class PromptRegistry:
    def __init__(self, prompts_dir: Path) -> None:
        self.prompts_dir = prompts_dir
        self._records: list[PromptRecord] = []
        self.reload()

    def reload(self) -> None:
        self._records = []
        for path in sorted(self.prompts_dir.glob("*.yaml")):
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            self._records.append(
                PromptRecord(
                    id=raw["id"],
                    version=str(raw["version"]),
                    owner=raw["owner"],
                    description=raw["description"],
                    task_type=raw["task_type"],
                    input_schema=raw["input_schema"],
                    output_schema=raw["output_schema"],
                    template=raw["template"],
                    model_variants=raw.get("model_variants", {}),
                    default_params=raw.get("default_params", {}),
                    changelog=raw.get("changelog", []),
                    created_at=str(raw.get("created_at", "")),
                    path=path,
                )
            )

    def list(self, prompt_id: str | None = None) -> list[PromptRecord]:
        rows = self._records
        if prompt_id:
            rows = [r for r in rows if r.id == prompt_id]
        return sorted(rows, key=lambda r: (r.id, r.version))

    def get(
        self,
        prompt_id: str,
        version: str | None = None,
        model: str | None = None,
    ) -> PromptRecord:
        matches = [r for r in self._records if r.id == prompt_id]
        if not matches:
            raise KeyError(f"Unknown prompt id: {prompt_id}")
        if version in (None, "latest"):
            rec = sorted(matches, key=lambda r: _semver_key(r.version))[-1]
        else:
            rec = next((r for r in matches if r.version == version), None)
            if rec is None:
                raise KeyError(f"Unknown version {version} for {prompt_id}")
        if model and model not in rec.model_variants and model != "mock":
            # still usable; caller may rely on default_params
            pass
        return rec

    def inventory(self) -> list[dict[str, Any]]:
        return [
            {
                "id": r.id,
                "version": r.version,
                "task_type": r.task_type,
                "owner": r.owner,
                "input_schema": r.input_schema,
                "output_schema": r.output_schema,
                "created_at": r.created_at,
            }
            for r in self.list()
        ]


def _semver_key(v: str) -> tuple[int, int, int]:
    parts = [int(x) for x in v.split(".")[:3]]
    while len(parts) < 3:
        parts.append(0)
    return parts[0], parts[1], parts[2]


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def dump_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
