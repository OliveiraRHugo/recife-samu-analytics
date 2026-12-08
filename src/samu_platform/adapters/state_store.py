import json
from dataclasses import asdict
from pathlib import Path

from samu_platform.domain.models import ResourceState


class JsonStateStore:
    def __init__(self, state_file: Path) -> None:
        self._state_file = state_file

    def _load_all(self) -> dict[str, dict[str, str | None]]:
        if not self._state_file.exists():
            return {}
        raw = json.loads(self._state_file.read_text(encoding="utf-8"))
        return dict(raw)

    def get(self, resource_id: str) -> ResourceState | None:
        data = self._load_all().get(resource_id)
        if data is None:
            return None
        return ResourceState(
            resource_id=str(data["resource_id"]),
            last_modified=data.get("last_modified"),
            content_hash=data.get("content_hash"),
            url=str(data["url"]),
            ingested_at=str(data["ingested_at"]),
        )

    def save(self, state: ResourceState) -> None:
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        all_states = self._load_all()
        all_states[state.resource_id] = asdict(state)

        tmp_file = self._state_file.with_suffix(".tmp")
        tmp_file.write_text(json.dumps(all_states, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp_file.replace(self._state_file)
