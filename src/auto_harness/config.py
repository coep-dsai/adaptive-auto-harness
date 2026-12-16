"""Load trusted local harness profiles. Paths are relative to the profile."""
import json
import math
from pathlib import Path

import yaml

from .schemas import HarnessConfig


def _mapping(path: Path, keys: set[str]) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding='utf-8'))
    except yaml.YAMLError as exc:
        raise ValueError(f'Invalid YAML: {path}') from exc
    if not isinstance(data, dict) or set(data) != keys:
        raise ValueError(f'{path}: expected keys {sorted(keys)}')
    return data


def _text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{label} must be a nonempty string')
    return value.strip()


def load_config(path: str | Path) -> HarnessConfig:
    path = Path(path).resolve()
    data = _mapping(path, {
        'config_id', 'model_name', 'temperature', 'max_steps', 'max_tokens',
        'timeout_seconds', 'system_prompt_file', 'tool_schemas_file',
        'memory_policy_file',
    })
    for key in ('config_id', 'model_name'):
        data[key] = _text(data[key], key)
    for key in ('max_steps', 'max_tokens'):
        if type(data[key]) is not int or data[key] <= 0:
            raise ValueError(f'{key} must be a positive integer')
    for key in ('temperature', 'timeout_seconds'):
        value = data[key]
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f'{key} must be a finite number')
        if value < 0 or (key == 'timeout_seconds' and value == 0):
            raise ValueError(f'Invalid {key}')

    def asset(key: str) -> Path:
        return path.parent / _text(data.pop(key), key)

    prompt = asset('system_prompt_file').read_text(encoding='utf-8')
    _text(prompt, 'system prompt')
    tools = json.loads(asset('tool_schemas_file').read_text(encoding='utf-8'))
    if not isinstance(tools, list) or not all(isinstance(t, dict) for t in tools):
        raise ValueError('Tool schemas must be a JSON array of objects')
    policy = _mapping(asset('memory_policy_file'), {'policy'})
    return HarnessConfig(**data, system_prompt=prompt.rstrip('\n'),
                         tool_schemas=tuple(tools),
                         memory_policy=_text(policy['policy'], 'policy'))
