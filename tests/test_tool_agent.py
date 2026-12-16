import pytest

from auto_harness.agent import MockAgent
from auto_harness.interfaces import Agent
from auto_harness.tool_agent import ToolMockAgent
from auto_harness.tools import invoke_tool


def test_agents():
    assert isinstance(MockAgent(), Agent)
    assert isinstance(ToolMockAgent(), Agent)


@pytest.mark.parametrize('operation,expected', [
    ('add', 9), ('subtract', 5), ('multiply', 14), ('divide', 3.5),
])
def test_calculator(operation, expected):
    call = invoke_tool('calculator', dict(a=7, b=2, operation=operation))
    assert call.result == expected and call.error is None
    assert call.duration_ms >= 0


@pytest.mark.parametrize('name,args,error', [
    ('missing', {}, 'unknown_tool'),
    ('calculator', dict(a=1, b=0, operation='divide'), 'division_by_zero'),
    ('calculator', dict(a=True, b=2, operation='add'), 'invalid_arguments'),
    ('reverse_text', {}, 'invalid_arguments'),
    ('reverse_text', {'text': 1}, 'invalid_arguments'),
])
def test_failure_records(name, args, error):
    call = invoke_tool(name, args)
    assert call.result is None and call.error == error


def test_agent_output():
    agent = ToolMockAgent()
    prompt = '{"tool":"reverse_text","arguments":{"text":"abc"}}'
    assert agent.run(prompt) == 'cba'
    assert agent.execute(prompt).call_id != agent.execute(prompt).call_id


def test_agent_error():
    with pytest.raises(RuntimeError, match='unknown_tool'):
        ToolMockAgent().run('{"tool":"missing","arguments":{}}')


def test_invalid_request():
    with pytest.raises(ValueError):
        ToolMockAgent().run('{}')
