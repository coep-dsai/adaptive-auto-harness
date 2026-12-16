"""Opt-in deterministic mock using explicit JSON requests."""
import json

from .schemas import ToolCall
from .tools import invoke_tool


class ToolMockAgent:
    def execute(self, prompt: str) -> ToolCall:
        request = json.loads(prompt)
        if not isinstance(request, dict) or set(request) != {'tool', 'arguments'}:
            raise ValueError('expected tool and arguments')
        return invoke_tool(request['tool'], request['arguments'])

    def run(self, prompt: str) -> str:
        call = self.execute(prompt)
        if call.error:
            raise RuntimeError(f'{call.tool_name}: {call.error}')
        return str(call.result)
