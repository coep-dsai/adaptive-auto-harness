"""Tests for execution schemas."""

from dataclasses import FrozenInstanceError, asdict
import json

import pytest

from auto_harness.schemas import (
    AgentResponse,
    ExecutionStep,
    ExecutionTrace,
    HarnessConfig,
    TokenUsage,
    ToolCall,
)


TIMESTAMP = "2026-12-14T10:30:00+00:00"


def create_trace() -> ExecutionTrace:

    step = ExecutionStep(
        step_number=1,
        step_type="final_output",
        timestamp=TIMESTAMP,
        content="60",
    )

    return ExecutionTrace(
        trace_id="trace_001",
        run_id="run_001",
        task_id="math_001",
        config_id="baseline_v1",
        steps=(step,),
    )


def test_default_harness_config():

    config = HarnessConfig()

    assert config.model_name == "mock"
    assert config.max_steps == 10
    assert config.max_tokens == 2048


def test_invalid_step_budget():

    with pytest.raises(ValueError):
        HarnessConfig(max_steps=0)


def test_invalid_token_budget():

    with pytest.raises(ValueError):
        HarnessConfig(max_tokens=-1)


def test_config_is_frozen():

    config = HarnessConfig()

    with pytest.raises(FrozenInstanceError):
        config.max_steps = 20


def test_token_usage_total():

    usage = TokenUsage(
        input_tokens=100,
        output_tokens=50,
    )

    assert usage.total_tokens == 150


def test_unknown_token_usage():

    usage = TokenUsage()

    assert usage.total_tokens is None


def test_negative_token_usage():

    with pytest.raises(ValueError):
        TokenUsage(input_tokens=-10)


def test_tool_call():

    call = ToolCall(
        call_id="call_001",
        tool_name="calculator",
        arguments={"a": 2, "b": 3},
        result=5,
    )

    assert call.tool_name == "calculator"
    assert call.result == 5


def test_negative_tool_duration():

    with pytest.raises(ValueError):

        ToolCall(
            call_id="call_001",
            tool_name="calculator",
            duration_ms=-1,
        )


def test_invalid_step_number():

    with pytest.raises(ValueError):

        ExecutionStep(
            step_number=0,
            step_type="model_call",
            timestamp=TIMESTAMP,
        )


def test_tool_step_requires_tool_call():

    with pytest.raises(ValueError):

        ExecutionStep(
            step_number=1,
            step_type="tool_call",
            timestamp=TIMESTAMP,
        )


def test_trace_step_count():

    trace = create_trace()

    assert trace.total_steps == 1
    assert trace.total_tool_calls == 0


def test_nonsequential_trace_rejected():

    step = ExecutionStep(
        step_number=2,
        step_type="final_output",
        timestamp=TIMESTAMP,
        content="60",
    )

    with pytest.raises(ValueError):

        ExecutionTrace(
            trace_id="trace_001",
            run_id="run_001",
            task_id="math_001",
            config_id="baseline_v1",
            steps=(step,),
        )


def test_completed_agent_response():

    response = AgentResponse(
        output="60",
        termination_reason="completed",
        trace=create_trace(),
    )

    assert response.output == "60"
    assert response.termination_reason == "completed"


def test_completed_response_requires_output():

    with pytest.raises(ValueError):

        AgentResponse(
            output=None,
            termination_reason="completed",
            trace=create_trace(),
        )


def test_trace_json_serialization():

    trace = create_trace()

    serialized = json.dumps(asdict(trace))
    restored = json.loads(serialized)

    assert restored["task_id"] == "math_001"
    assert restored["steps"][0]["content"] == "60"


def test_tool_call_not_double_counted():

    call = ToolCall(
        call_id="call_001",
        tool_name="calculator",
    )

    steps = (
        ExecutionStep(
            step_number=1,
            step_type="tool_call",
            timestamp=TIMESTAMP,
            tool_call=call,
        ),
        ExecutionStep(
            step_number=2,
            step_type="tool_result",
            timestamp=TIMESTAMP,
            tool_call=call,
        ),
    )

    trace = ExecutionTrace(
        trace_id="trace_001",
        run_id="run_001",
        task_id="math_001",
        config_id="baseline_v1",
        steps=steps,
    )

    assert trace.total_steps == 2
    assert trace.total_tool_calls == 1