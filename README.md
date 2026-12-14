# Adaptive Auto Harness for Agentic AI Applications

A lightweight Python framework for evaluating agents and studying how past failures can guide the choice of future tests.

**Status:** Early development · **Python:** 3.11+ · **Package version:** `0.1.0`

The current harness runs a deterministic mock agent against a versioned JSON dataset, checks each answer against explicit ground truth, and saves a structured experiment report. It runs locally without a GPU, model API, database, or third-party runtime dependencies.

> **Implementation scope:** This README describes the `feature/experiment-tracking` implementation. Until it is merged, `main` contains the earlier baseline. Tool use, adaptive selection, and LLM integration are planned, not implemented.

## Quick start

Install Git and Python 3.11 or newer. Clone the repository and run the commands from the directory containing `pyproject.toml`.

```bash
git clone https://github.com/coep-dsai/adaptive-auto-harness.git
cd adaptive-auto-harness
# Before the experiment-tracking PR is merged:
git switch feature/experiment-tracking
python -m venv .venv
```

Activate the environment using the command for your shell:

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

Install the package in editable mode with the development dependencies, run the tests, and start an experiment:

```bash
python -m pip install -e ".[dev]"
python -m pytest -v
python -m auto_harness --name baseline_test
```

### What a successful first run looks like

```text
[PASS] math_001
[FAIL] math_002
[PASS] geo_001
[PASS] str_001
[FAIL] logic_001

Total Tasks     : 5
Passed          : 3
Failed          : 2
Success Rate    : 60.00%
```

**The two failures are intentional.** The mock agent returns `50` instead of `60` for a multiplication task and `Yes` instead of `No` when asked whether 17 is even. These cases check that the evaluator catches wrong answers. The 60% score is not a benchmark of model intelligence. The framework's automated tests should all pass.

The CLI also prints the run ID, timestamp, agent timing, and saved report path. Repeating the default run should reproduce the same task outcomes, not identical timestamps, IDs, or durations.

## Command-line reference

```bash
python -m auto_harness --help
python -m auto_harness --version
python -m auto_harness --dataset datasets/basic_tasks_v1.json --name baseline_01 --output-dir results/baseline
```

| Option | Default | Purpose |
| --- | --- | --- |
| `--dataset` | `datasets/basic_tasks_v1.json` | Path to the input JSON file |
| `--name` | `baseline_evaluation` | Human-readable label stored in report metadata |
| `--output-dir` | `results` | Directory for generated reports; created if missing |
| `--version` | — | Print the package version and exit |
| `-h`, `--help` | — | Show available arguments and exit |

Relative paths resolve from the current working directory. The experiment name is a label, not the filename. You can repeat a named experiment without replacing earlier reports.

## How evaluation works

1. **Load and validate.** The loader checks the dataset version, task fields, non-empty strings, and unique task IDs before running the agent.
2. **Execute.** The runner processes every task sequentially in dataset order. The agent receives the prompt, not the expected output.
3. **Measure.** `time.perf_counter()` measures each agent invocation in milliseconds. Dataset loading, grading, and report writing are excluded.
4. **Grade.** The evaluator applies `strip().casefold()` to both strings and checks exact equality. `" New Delhi "` matches `"new delhi"`; `"4.0"` does not match `"4"`.
5. **Report.** The harness prints a summary and writes the metadata, aggregate metrics, and individual results to JSON.

### Failure handling

| `failure_reason` | Meaning |
| --- | --- |
| `null` | The normalized answer matched |
| `incorrect_output` | The agent returned a nonmatching string |
| `invalid_output_type` | The agent returned a non-string value |
| `agent_error: <message>` | The agent raised an exception during execution |

An ordinary agent exception is recorded against that task and execution continues. Invalid dataset files and report-writing errors are CLI errors, not agent failures. The harness does not enforce timeouts or step budgets.

## Dataset format

The included `datasets/basic_tasks_v1.json` contains five tasks across arithmetic, geography, string manipulation, and logic. A minimal valid dataset looks like this:

```json
{
  "dataset_version": "1.0",
  "tasks": [
    {
      "task_id": "math_001",
      "category": "arithmetic",
      "prompt": "What is 2 + 2?",
      "expected_output": "4"
    }
  ]
}
```

Only version `"1.0"` is supported. Each task must contain exactly the four fields shown above, all as non-empty strings. IDs must be unique within the file. Keep numeric answers quoted. Extra task fields such as `difficulty` and `tags` are not yet accepted.

**Adding a task does not teach the mock agent a new response.** `MockAgent` uses an exact prompt-to-response lookup and returns `"Unknown"` for unfamiliar prompts. To create a controlled pass or failure, add a corresponding response in `src/auto_harness/agent.py`. Keep the expected answer in the dataset independent of the response mapping.

## Experiment reports

Each run creates `<output-dir>/<run_id>.json`. The ID combines a UTC timestamp with eight hexadecimal characters from a UUID4, for example `20261214T103000Z_a81bc239`. Exclusive file creation prevents an existing report from being overwritten if an ID collides.

The following example illustrates a report for the **one-task dataset above**, not the five-task default run. Timing and identifiers are illustrative.

```json
{
  "report_version": "1.0",
  "metadata": {
    "run_id": "20261214T103000Z_a81bc239",
    "experiment_name": "single_task_check",
    "timestamp": "2026-12-14T10:30:00+00:00",
    "dataset_path": "datasets/single_task.json",
    "dataset_version": "1.0",
    "agent_name": "MockAgent",
    "harness_version": "0.1.0"
  },
  "metrics": {
    "total_tasks": 1,
    "passed": 1,
    "failed": 0,
    "success_rate": 100.0,
    "total_duration_ms": 0.002,
    "average_duration_ms": 0.002
  },
  "results": [
    {
      "task_id": "math_001",
      "expected_output": "4",
      "actual_output": "4",
      "passed": true,
      "duration_ms": 0.002,
      "failure_reason": null
    }
  ]
}
```

- **Success rate** is `100 × passed / total_tasks`. Exceptions and invalid outputs count as failures. For an empty dataset, the implementation returns `0.0` and reports average latency as `null`; no tasks were evaluated.
- **Latency** summarizes agent invocation time, not end-to-end experiment time. Mock lookup timings are not representative of LLM latency.
- **Reproducibility:** Reports identify the dataset path and version but do not capture a content hash, Git revision, or full environment. For comparisons, keep the input file and record `git rev-parse HEAD` alongside the report.

Generated JSON files under `results/` are ignored by Git. Reports contain expected answers, agent output, and potentially exception text. Review them before sharing; never commit credentials or private data.

## Code organization

| Path | Responsibility |
| --- | --- |
| `src/auto_harness/__init__.py` | Package version |
| `src/auto_harness/__main__.py` | CLI, experiment configuration, and component wiring |
| `src/auto_harness/schemas.py` | Frozen `Task`, `EvaluationResult`, and `ExperimentMetadata` dataclasses |
| `src/auto_harness/loader.py` | JSON loading and validation |
| `src/auto_harness/agent.py` | Deterministic `MockAgent` |
| `src/auto_harness/runner.py` | Sequential execution, timing, and agent error handling |
| `src/auto_harness/evaluation.py` | Answer comparison and success rate |
| `src/auto_harness/tracking.py` | Run IDs and UTC timestamps |
| `src/auto_harness/reporting.py` | Aggregate metrics, terminal summaries, and JSON reports |
| `datasets/` | Versioned synthetic tasks |
| `tests/` | Automated tests |
| `docs/`, `examples/`, `experiments/` | Supporting documentation and experiment materials |

The runner accepts tasks and an agent instance rather than constructing them internally. Its current type annotation still names `MockAgent`; a provider-independent agent interface is planned.

## Testing and troubleshooting

```bash
python -m pytest -v
```

The baseline and experiment-tracking work define 13 unit tests: six for evaluation, three for tracking, and four for reporting. They cover normalization, correct and incorrect responses, empty results, timestamps, report serialization, and overwrite protection. Full CLI integration and runner failure-path coverage remain planned.

### `No module named auto_harness`

Check which interpreter is running and whether the editable package is installed there:

```bash
python -c "import sys; print(sys.executable)"
python -m pip show adaptive-auto-harness
```

The interpreter should be inside the project's `.venv`. On Windows, you can bypass shell activation from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m auto_harness --help
```

### `Dataset not found`

Run from the directory containing `pyproject.toml`, or pass an absolute path using `--dataset`.

## Research direction

**Under an equal test budget, can failure-informed selection find more distinct failing cases than fixed or random selection?**

The current runner evaluates every task. It does not yet read historical reports to select tests or modify the agent. The planned comparison will use a common candidate pool and equal execution budgets:

| Strategy | Planned selection rule |
| --- | --- |
| Fixed | Execute a predefined sequence of tasks |
| Random | Sample candidates using a recorded seed |
| Adaptive | Prioritize tasks related to observed failures while reserving budget for exploration |

The primary measure will be unique failing task IDs discovered per budget. Secondary measures will include failure-category coverage, regressions, tool-use validity, latency, and cost where reliable usage data exists. Experiments will report pool size, budget, repetitions, seeds, and limitations. No adaptive advantage has been demonstrated.

## Six-month roadmap

| Phase | Focus | Status |
| --- | --- | --- |
| Month 1 | Baseline runner, CLI, experiment tracking, expanded dataset, and first release | Baseline working; tracking on feature branch; dataset expansion next |
| Month 2 | Loader, runner, CLI, malformed-output, and repeatability tests | Initial unit tests in place |
| Month 3 | Agent interface, mock tools, step budgets, and execution traces | Planned |
| Month 4 | Failure taxonomy and transparent adaptive prioritization | Planned |
| Month 5 | Equal-budget comparisons and optional hosted LLM integration | Planned |
| Month 6 | Robustness analysis, reproducible scripts, charts, documentation, and demo | Planned |

The next milestone targets a separate 25-task capability dataset, systematic mock-agent weaknesses, and category-level metrics while retaining the original five tasks for regression checks.

This is an educational evaluation project, not a model-training system or a reproduction of a specific research benchmark. The core project will remain runnable without paid infrastructure.
