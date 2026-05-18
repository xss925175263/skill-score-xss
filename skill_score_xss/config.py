from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class LLMConfig:
    base_url: str = ""
    api_key: str = ""
    model: str = ""
    timeout_seconds: int = 60
    temperature: float = 0.0

    @property
    def enabled(self) -> bool:
        return bool(self.base_url and self.api_key and self.model)


def parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def load_llm_config(path: Path) -> LLMConfig:
    values = parse_env_file(path)
    return LLMConfig(
        base_url=values.get("LLM_BASE_URL", ""),
        api_key=values.get("LLM_API_KEY", ""),
        model=values.get("LLM_MODEL", ""),
        timeout_seconds=int(values.get("LLM_TIMEOUT_SECONDS", "60") or 60),
        temperature=float(values.get("LLM_TEMPERATURE", "0") or 0),
    )
