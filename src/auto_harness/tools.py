"""Deterministic local tools. No dynamic code evaluation."""
import operator
from time import perf_counter
from typing import Any
from uuid import uuid4

from .schemas import ToolCall


def _calculator(*, a: int, b: int, operation: str) -> int | float:
    if type(a) is not int or type(b) is not int:
        raise ValueError('expected integer operands')
    operations = {'add': operator.add, 'subtract': operator.sub,
                  'multiply': operator.mul, 'divide': operator.truediv}
    if not isinstance(operation, str) or operation not in operations:
        raise ValueError('unsupported operation')
    return operations[operation](a, b)


def _reverse_text(*, text: str) -> str:
    if not isinstance(text, str):
        raise ValueError('expected a string')
    return text[::-1]


_TOOLS = {'calculator': _calculator, 'reverse_text': _reverse_text}


def invoke_tool(name: str, arguments: dict[str, Any]) -> ToolCall:
    """Return one completed invocation. A nonblank name and dict are required."""
    if not isinstance(name, str) or not name.strip() or not isinstance(arguments, dict):
        raise ValueError('expected a tool name and argument dictionary')
    args = dict(arguments)
    result = error = None
    start = perf_counter()
    tool = _TOOLS.get(name)
    if tool is None:
        error = 'unknown_tool'
    else:
        try:
            result = tool(**args)
        except ZeroDivisionError:
            error = 'division_by_zero'
        except (TypeError, ValueError, OverflowError):
            error = 'invalid_arguments'
    elapsed = (perf_counter() - start) * 1000
    return ToolCall(call_id=uuid4().hex, tool_name=name, arguments=args,
                    result=result, error=error, duration_ms=elapsed)
