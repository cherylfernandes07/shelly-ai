# =============================================================================
# shell/__init__.py — Shell Package Entry Point
# =============================================================================
#
# This file makes `shell/` a Python package so you can import from it:
#
#   from shell.tracing import create_trace
#   from shell.llm import llm_call_async
#   from shell.guardrails import validate_input
#   from shell.logging import get_logger, configure_logging
#
# It also re-exports the most commonly used functions so apps can do a
# single import if they want:
#
#   from shell import create_trace, llm_call_async, validate_input, get_logger
#
# =============================================================================

from shell.tracing import create_trace, create_span, end_span, trace_agent_call
from shell.llm import llm_call, llm_call_async, llm_call_stream, build_messages
from shell.guardrails import validate_input, validate_output, GuardResult
from shell.logging import configure_logging, get_logger, set_trace_id, get_trace_id

__all__ = [
    # Tracing
    "create_trace",
    "create_span",
    "end_span",
    "trace_agent_call",
    # LLM
    "llm_call",
    "llm_call_async",
    "llm_call_stream",
    "build_messages",
    # Guardrails
    "validate_input",
    "validate_output",
    "GuardResult",
    # Logging
    "configure_logging",
    "get_logger",
    "set_trace_id",
    "get_trace_id",
]