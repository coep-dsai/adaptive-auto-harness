from pathlib import Path
from shutil import copytree

import pytest
import yaml

from auto_harness.config import load_config

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def profile(tmp_path):
    for folder in ('configs', 'prompts'):
        copytree(ROOT / folder, tmp_path / folder)
    return tmp_path / 'configs' / 'baseline.yaml'


def test_baseline(profile, monkeypatch):
    monkeypatch.chdir(profile.parent)
    config = load_config(profile)
    assert config.config_id == 'baseline_v1'
    assert config.model_name == 'mock'
    assert config.memory_policy == 'none'
    assert config.tool_schemas == ()
    assert config.max_steps == 10
    assert config.max_tokens == 2048


def test_external_assets(profile):
    (profile.parent.parent / 'prompts/system_prompt.txt').write_text('Answer briefly.')
    profile.with_name('tool_schemas.json').write_text('[{"name":"calculator"}]')
    config = load_config(profile)
    assert config.system_prompt == 'Answer briefly.'
    assert config.tool_schemas[0]['name'] == 'calculator'


@pytest.mark.parametrize('key,value', [
    ('max_steps', False), ('max_steps', 0), ('max_tokens', 2.5),
    ('timeout_seconds', 0), ('temperature', float('nan')),
    ('model_name', ' '), ('unknown', 1),
])
def test_invalid_profile(profile, key, value):
    data = yaml.safe_load(profile.read_text())
    data[key] = value
    profile.write_text(yaml.safe_dump(data))
    with pytest.raises(ValueError):
        load_config(profile)


def test_missing_asset(profile):
    profile.with_name('memory_policy.yaml').unlink()
    with pytest.raises(FileNotFoundError):
        load_config(profile)


def test_invalid_tools(profile):
    profile.with_name('tool_schemas.json').write_text('{}')
    with pytest.raises(ValueError):
        load_config(profile)
