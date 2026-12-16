"""Data contracts for the Adaptive Auto-Harness."""

from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass(frozen=True)
class Task:
    """An individual evaluation task."""

    task_id: str
    category: str
    prompt: str
    expected_output: str


@dataclass(frozen=True)
class EvaluationResult:
    """Final evaluation outcome for an individual task."""

    task_id: str
    expected_output: str
    actual_output: str | None
    passed: bool
    duration_ms: float
    failure_reason: str | None = None


@dataclass(frozen=True)
class ExperimentMetadata:
    """Metadata describing an evaluation experiment."""

    run_id: str
    experiment_name: str
    timestamp: str
    dataset_path: str
    dataset_version: str
    agent_name: str
    harness_version: str


# ============================================================
# EXECUTION EVENT TYPES
# ============================================================


StepType = Literal[
    "model_call",
    "tool_call",
    "tool_result",
    "final_output",
    "error",
]


TerminationReason = Literal[
    "completed",
    "agent_error",
    "tool_error",
    "step_limit",
    "token_limit",
    "timeout",
    "context_overflow",
    "invalid_output",
]



@dataclass(frozen=True)
class HarnessConfig:
    """Configuration controlling agent execution."""

    config_id: str = "baseline_v1"
    model_name: str = "mock"

    system_prompt: str = (
        "You are a helpful assistant. "
        "Complete the given task accurately."
    )

    temperature: float = 0.0

    max_steps: int = 10
    max_tokens: int = 2048
    timeout_seconds: float = 30.0

    tool_schemas: tuple[dict[str, Any], ...] = field(
        default_factory=tuple
    )

    memory_policy: str = "none"

    def __post_init__(self) -> None:

        if not self.config_id.strip():
            raise ValueError("config_id cannot be empty")

        if not self.model_name.strip():
            raise ValueError("model_name cannot be empty")

        if self.max_steps <= 0:
            raise ValueError("max_steps must be positive")

        if self.max_tokens <= 0:
            raise ValueError("max_tokens must be positive")

        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")

        if self.temperature < 0:
            raise ValueError("temperature cannot be negative")
    


@dataclass(frozen=True)
class TokenUsage:
    """Token usage and estimated model invocation cost."""

    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated_cost_usd: float | None = None

    def __post_init__(self) -> None:

        if self.input_tokens is not None:
            if self.input_tokens < 0:
                raise ValueError(
                    "input_tokens cannot be negative"
                )

        if self.output_tokens is not None:
            if self.output_tokens < 0:
                raise ValueError(
                    "output_tokens cannot be negative"
                )

        if self.estimated_cost_usd is not None:
            if self.estimated_cost_usd < 0:
                raise ValueError(
                    "estimated_cost_usd cannot be negative"
                )

    @property
    def total_tokens(self) -> int | None:

        if self.input_tokens is None:
            return None

        if self.output_tokens is None:
            return None

        return self.input_tokens + self.output_tokens


@dataclass(frozen=True)
class ToolCall:
    """A tool invocation and its observed outcome."""

    call_id: str
    tool_name: str

    arguments: dict[str, Any] = field(
        default_factory=dict
    )

    result: Any = None

    duration_ms: float = 0.0
    error: str | None = None

    def __post_init__(self) -> None:

        if not self.call_id.strip():
            raise ValueError("call_id cannot be empty")

        if not self.tool_name.strip():
            raise ValueError("tool_name cannot be empty")

        if self.duration_ms < 0:
            raise ValueError(
                "duration_ms cannot be negative"
            )



@dataclass(frozen=True)
class ExecutionStep:
    """A single observable event during agent execution."""

    step_number: int
    step_type: StepType
    timestamp: str

    duration_ms: float = 0.0

    content: str | None = None
    tool_call: ToolCall | None = None
    token_usage: TokenUsage | None = None
    error: str | None = None

    def __post_init__(self) -> None:

        if self.step_number < 1:
            raise ValueError(
                "step_number must start from 1"
            )

        if self.duration_ms < 0:
            raise ValueError(
                "duration_ms cannot be negative"
            )

        if self.step_type not in {
            "model_call",
            "tool_call",
            "tool_result",
            "final_output",
            "error",
        }:
            raise ValueError(
                f"Invalid step type: {self.step_type}"
            )

        if self.step_type in {"tool_call", "tool_result"}:
            if self.tool_call is None:
                raise ValueError(
                    "Tool events require a ToolCall"
                )

        if self.step_type == "error" and not self.error:
            raise ValueError(
                "Error events require an error message"
            )


@dataclass(frozen=True)
class ExecutionTrace:
    """Chronological execution record for a single task."""

    trace_id: str
    run_id: str
    task_id: str
    config_id: str

    steps: tuple[ExecutionStep, ...] = field(
        default_factory=tuple
    )

    token_usage: TokenUsage = field(
        default_factory=TokenUsage
    )

    total_duration_ms: float = 0.0

    def __post_init__(self) -> None:

        if self.total_duration_ms < 0:
            raise ValueError(
                "total_duration_ms cannot be negative"
            )

        for expected_number, step in enumerate(
            self.steps,
            start=1,
        ):

            if step.step_number != expected_number:
                raise ValueError(
                    "Execution steps must be sequential"
                )

    @property
    def total_steps(self) -> int:
        return len(self.steps)

    @property
    def total_tool_calls(self) -> int:
        return sum(
            step.step_type == "tool_call"
            for step in self.steps
        )


@dataclass(frozen=True)
class AgentResponse:
    """Standardized response returned by an agent."""

    output: str | None
    termination_reason: TerminationReason

    trace: ExecutionTrace

    error: str | None = None

    def __post_init__(self) -> None:

        if self.termination_reason not in {
            "completed",
            "agent_error",
            "tool_error",
            "step_limit",
            "token_limit",
            "timeout",
            "context_overflow",
            "invalid_output",
        }:
            raise ValueError(
                "Invalid termination reason"
            )

        if self.termination_reason == "completed":
            if not isinstance(self.output, str):
                raise ValueError(
                    "Completed execution requires string output"
                )