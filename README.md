# Adaptive Auto-Harness · Pod A — Harness & Mutator

**Phase 1: Analyze · Python 3.11+ · Package 0.1.0 · Step 4: Agent interface and mock tools**

We are building an instrumented agent wrapper to study whether changes to prompts, tool descriptions, and memory policies improve first-attempt task success under a fixed token budget, without changing model weights.

The current CLI runs a deterministic mock agent and saves task outcomes, timing, and experiment metadata. **The execution schemas are implemented and tested, but the runner does not yet emit step-level traces, measure token usage, or enforce execution budgets.** The configuration loader requires `PyYAML>=6.0,<7` in the `pyproject.toml` runtime dependencies. No GPU or model API is required.

## Quick start

From a checkout containing the configuration loader, run these commands in the directory containing `pyproject.toml`:

```bash
python -m venv .venv
```

Activate the environment with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS/Linux. Then run:

```bash
python -m pip install -e ".[dev]"
python -m pytest -v
python -m auto_harness --name schema_regression_test
```

The expected baseline is **3 passed, 2 failed, 60% task success**. The mock agent deliberately answers `math_002` and `logic_001` incorrectly. These failures verify the grader; they are not failed unit tests or a measure of model quality.

### CLI options

| Option | Default or behavior |
| --- | --- |
| `--dataset` | `datasets/basic_tasks_v1.json` |
| `--name` | `baseline_evaluation` — report label, not filename |
| `--output-dir` | `results` — created if missing |
| `--help`, `--version` | Show usage or package version and exit |

```bash
python -m auto_harness --dataset datasets/basic_tasks_v1.json --name baseline_01 --output-dir results/baseline
```

Relative paths resolve from the working directory. If Python cannot find `auto_harness`, check `python -c "import sys; print(sys.executable)"` and reinstall with the project's virtual environment active.

## Step 4 · Agent interface and mock tools

`interfaces.Agent` is a structural protocol for `run(prompt: str) -> str`. Existing agents need no inheritance. Runtime protocol checks confirm method presence, not the full signature. `ToolMockAgent` is an opt-in Python test double, not a language model: the caller selects the tool in a JSON request.

```python
from auto_harness.interfaces import Agent
from auto_harness.tool_agent import ToolMockAgent

agent: Agent = ToolMockAgent()
request = '{"tool":"calculator","arguments":{"a":12,"b":5,"operation":"multiply"}}'
assert agent.run(request) == '60'
```

Use `ToolMockAgent().execute(request)` **instead of** `run` to inspect a `ToolCall` with ID, arguments, result, duration and error. Each invocation executes the tool once. The fixed registry in `tools.py` supports `calculator` (integer operands; add, subtract, multiply, divide) and `reverse_text` (string `text`). Division uses Python true division. Unknown tools, invalid arguments and division by zero produce error records; `run` raises `RuntimeError` on those errors. Malformed requests raise `ValueError`.

The default CLI still uses `MockAgent`. The registry is not yet driven by profile files. Multi-step traces and structured `AgentResponse` integration are future work.

## Step 3 · External harness configuration

[`load_config()`](src/auto_harness/config.py) reads a trusted local YAML profile and returns a validated `HarnessConfig`. **The loader is available through Python, not the CLI.** Editing a profile changes the loaded object, not the current mock run.

| File | Purpose |
| --- | --- |
| [`configs/baseline.yaml`](configs/baseline.yaml) | Model settings, budgets, and paths to the three assets below |
| [`prompts/system_prompt.txt`](prompts/system_prompt.txt) | Nonempty UTF-8 instructions |
| [`configs/tool_schemas.json`](configs/tool_schemas.json) | JSON array of objects; `[]` means no tools |
| [`configs/memory_policy.yaml`](configs/memory_policy.yaml) | A single `policy` key; baseline value `none` |

### Load the baseline

From the repository root, after installing the package:

```bash
python -c "from auto_harness.config import load_config; print(load_config('configs/baseline.yaml'))"
```

The baseline profile contains:

```yaml
config_id: baseline_v1
model_name: mock
temperature: 0.0
max_steps: 10
max_tokens: 2048
timeout_seconds: 30.0
system_prompt_file: ../prompts/system_prompt.txt
tool_schemas_file: tool_schemas.json
memory_policy_file: memory_policy.yaml
```

### Try a new profile without changing the baseline

Copy `configs/baseline.yaml` to `configs/candidate_01.yaml`. Set `config_id: candidate_01` and `max_steps: 25` in the copy. Compare the profiles in Python:

```python
from auto_harness.config import load_config

baseline = load_config('configs/baseline.yaml')
candidate = load_config('configs/candidate_01.yaml')
assert (baseline.max_steps, candidate.max_steps) == (10, 25)
```

Asset references resolve relative to the profile's directory. Both profiles still share the same assets. To experiment with a new prompt, copy the prompt file and change only the candidate's `system_prompt_file` reference.

### Validation and limits

The loader uses `yaml.safe_load` and rejects missing or unexpected profile keys, blank identifiers, invalid numeric settings, empty prompts, and malformed asset structures. Step and token limits must be positive integers, temperature finite and nonnegative, and timeout finite and positive. Missing files raise `FileNotFoundError`; invalid content raises `ValueError`.

Tool validation checks the JSON container, not provider-specific fields. A memory policy is a name, not an active memory implementation. Budget enforcement and runtime configuration wiring remain future work. Keep credentials out of configuration files.

## Baseline evaluation

`loader.py` validates the dataset. `runner.py` passes each prompt to `MockAgent` in dataset order, times the call, and records exceptions or invalid output types. `evaluation.py` compares the expected and actual strings after `strip().casefold()`. This ignores surrounding whitespace and case, but `4` and `4.0` do not match.

### Dataset contract

```json
{
  "dataset_version": "1.0",
  "tasks": [
    {"task_id": "math_001", "category": "arithmetic", "prompt": "What is 2 + 2?", "expected_output": "4"}
  ]
}
```

Task IDs must be unique. Each task requires exactly the four non-empty string fields above. The mock agent uses exact prompt lookup and returns `Unknown` for unfamiliar prompts. The agent receives no expected answer from the runner.

### Reports

`tracking.py` generates a UTC timestamp and a run ID with a random UUID suffix. `reporting.py` creates `<output-dir>/<run_id>.json` without overwriting existing reports.

| Section | Contents |
| --- | --- |
| `report_version` | Report format `1.0` |
| `metadata` | Run ID, experiment name, timestamp, dataset path and version, agent name, harness version |
| `metrics` | Task counts, success percentage, total and mean agent invocation time in milliseconds |
| `results` | Per-task ID, expected and actual output, verdict, duration, and failure reason |

Failure reasons include `incorrect_output`, `invalid_output_type`, and `agent_error: <message>`. Empty runs report `0.0` success and no average latency. Timings exclude grading and file I/O. Keep the dataset and Git revision for comparisons; the report does not yet capture a content hash or commit ID. Do not commit credentials or sensitive report data.

## Execution schemas

[`src/auto_harness/schemas.py`](src/auto_harness/schemas.py) retains `Task`, `EvaluationResult`, and `ExperimentMetadata` and adds six frozen dataclasses. These define what the future wrapper will exchange, not new CLI features.

| Record | Purpose and constraints |
| --- | --- |
| `HarnessConfig` | Model, system prompt, temperature, tool schemas, memory policy, and positive execution limits. Defaults: `mock`, 10 steps, 2,048 tokens, 30 seconds. |
| `TokenUsage` | Optional input/output counts and estimated USD cost. `total_tokens` is unknown if either count is missing. |
| `ToolCall` | Call ID, tool name, arguments, result, duration, and error. |
| `ExecutionStep` | Numbered, timestamped event with optional content, usage, tool data, and error. Tool events require a `ToolCall`. |
| `ExecutionTrace` | Run, task, trace, and configuration IDs plus sequential events starting at 1, aggregate usage, and duration. |
| `AgentResponse` | Output, termination reason, trace, and optional error. `completed` requires a string output, not necessarily a correct answer. |

Events: `model_call`, `tool_call`, `tool_result`, `final_output`, `error`. A tool invocation and its result count as two events but one tool call.

Termination reasons: `completed`, `agent_error`, `tool_error`, `step_limit`, `token_limit`, `timeout`, `context_overflow`, `invalid_output`.

### Construct a trace without invoking a model

```python
from auto_harness.schemas import AgentResponse, ExecutionStep, ExecutionTrace, HarnessConfig

config = HarnessConfig()
step = ExecutionStep(
    step_number=1, step_type="final_output",
    timestamp="2026-01-01T00:00:00+00:00", content="4",
)
trace = ExecutionTrace(
    trace_id="trace_001", run_id="run_001", task_id="math_001",
    config_id=config.config_id, steps=(step,),
)
response = AgentResponse(output=step.content, termination_reason="completed", trace=trace)
assert response.trace.total_steps == 1
assert response.trace.total_tool_calls == 0
assert response.trace.token_usage.total_tokens is None
```

Frozen dataclasses do not freeze nested dictionaries. `dataclasses.asdict()` omits computed properties. Before logging real traces, redact sensitive values and ensure tool payloads are JSON-compatible. Trace-level usage is supplied separately, not automatically summed from steps.

## Verification

### Step 4 checks

```bash
python -m pytest tests/test_tool_agent.py -v
python -m pytest -q
python -m auto_harness --name tool_regression_test
```

The new module defines 13 cases. With all prior tests unchanged, expect 56 cases and the original 3/5 mock result. These are acceptance criteria, not verified counts.

### Step 3 verification commands

```bash
python -m pytest tests/test_config.py -v
python -m pytest -v
python -m auto_harness --name config_regression_test
```

The [configuration suite](tests/test_config.py) adds 11 cases covering profile-relative paths, asset overrides, invalid settings, missing files, and malformed tool containers. **Expected, not yet verified:** 43 tests total (32 previous + 11 new). The CLI should retain its 3/5 baseline. That regression check verifies existing behavior, not profile integration.

### Last verified baseline (Step 2)

Local verification of schema commit `c1b2080` on Windows, Python 3.11.9 and pytest 9.2.0:

| Test module | Passed | Coverage |
| --- | ---: | --- |
| `test_schemas.py` | 17 | Defaults, validation, event ordering, serialization, and tool-call counting |
| `test_evaluation.py` | 6 | Answer normalization and success rate |
| `test_reporting.py` | 4 | Metrics, persistence, and overwrite protection |
| `test_selection.py` | 2 | Seeded random selection and budget handling |
| `test_tracking.py` | 3 | Run IDs and timestamps |
| **Total** | **32** | **No failures** |

Run `python -m pytest tests/test_schemas.py -v` for the schema suite alone. The separate CLI regression run reproduced the expected five-task baseline. The selector tests do not imply that the default CLI selects a subset of tasks.

## Phase 1 checklist

- [x] Implement deterministic evaluation, experiment tracking, and JSON reporting.
- [x] Define execution schemas and verify baseline compatibility.
- [x] Define the external profile format and implement the loader and configuration tests.
- [ ] Verify the configuration suite and baseline regression locally.
- [x] Define the agent protocol, standalone tools, and a JSON-driven mock agent.
- [ ] Verify tool tests and baseline compatibility.
- [ ] Collect chronological traces and connect profiles to the runner.
- [ ] Integrate an LLM wrapper, enforce budgets, and record available token usage, latency, and cost.
- [ ] Verify successful, failed-tool, and budget-exhausted runs end to end. Add failure summaries, pass@1 reporting, and MLflow logging.

Later phases will use development traces to identify bottlenecks, propose configuration changes, and compare candidates on validation tasks. Keep the final test set separate and report pass@1 alongside token cost. No performance improvement has been established.