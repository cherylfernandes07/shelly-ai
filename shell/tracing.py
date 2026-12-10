from dotenv import load_dotenv
load_dotenv()  # loads your .env file into os.environ
import os
from langfuse import Langfuse
from functools import wraps
import uuid

# ---------------------------------------------------------------------------
# CLIENT SETUP
# ---------------------------------------------------------------------------
# Langfuse is our observability tool — it records every LLM call, every
# agent step, and every error so we can see exactly what happened on any
# request. Think of it like a flight recorder for your AI agents.
#
# We initialize one client here and reuse it everywhere.
# The keys come from your .env file — never hardcode them.
# ---------------------------------------------------------------------------
DEFAULT_LANGFUSE_HOST = "https://cloud.langfuse.com"


def langfuse_host() -> str:
    """
    Which Langfuse server to send traces to.

    Reads LANGFUSE_BASE_URL first (the name Langfuse's settings page shows),
    then LANGFUSE_HOST (the older name, still used by the Langfuse v2 SDK),
    then falls back to Langfuse Cloud. Set the right one for your region,
    e.g. https://us.cloud.langfuse.com, or traces won't show up.
    """
    return (
        os.environ.get("LANGFUSE_BASE_URL")
        or os.environ.get("LANGFUSE_HOST")
        or DEFAULT_LANGFUSE_HOST
    )


langfuse = Langfuse(
    public_key=os.environ.get("LANGFUSE_PUBLIC_KEY"),
    secret_key=os.environ.get("LANGFUSE_SECRET_KEY"),
    host=langfuse_host(),
)


# ---------------------------------------------------------------------------
# TRACE
# A trace is the top-level container for one user request.
# Example: a user asks to plan a trip to Paris — that whole request is
# one trace. Everything that happens inside it (flight search, hotel search,
# budget calc) becomes a span nested under this trace.
# ---------------------------------------------------------------------------
def create_trace(name: str, user_id: str = None, metadata: dict = None):
    """
    Start a new trace for a top-level request.

    Args:
        name:      Human-readable label, e.g. "plan-trip"
        user_id:   Clerk user ID so you can filter by user in Langfuse
        metadata:  Any extra context, e.g. {"destination": "Paris"}

    Returns:
        trace:     The Langfuse trace object (pass this into your agents)
        trace_id:  A UUID string you can attach to log lines for correlation
    """
    trace_id = str(uuid.uuid4())
    trace = langfuse.trace(
        id=trace_id,
        name=name,
        user_id=user_id,
        metadata=metadata or {},
    )
    return trace, trace_id


# ---------------------------------------------------------------------------
# SPAN
# A span is one step inside a trace.
# Example: the flight agent call is one span, the hotel agent call is another.
# Spans let you see which step was slow, which one failed, and what it
# received as input vs what it returned as output.
# ---------------------------------------------------------------------------
def create_span(trace, name: str, input: dict = None):
    """
    Start a span inside a trace (e.g. one sub-agent call).

    Args:
        trace:  The parent trace object returned by create_trace()
        name:   Label for this step, e.g. "flight-agent"
        input:  What was sent into this step (for debugging)

    Returns:
        span:   The open span — call end_span() when the step finishes
    """
    return trace.span(
        name=name,
        input=input or {},
    )


def end_span(span, output: dict = None, level: str = "DEFAULT"):
    """
    Close a span with its output.

    Call this when the step finishes — success or failure.
    Langfuse calculates the duration automatically from open → close time.

    Args:
        span:    The span returned by create_span()
        output:  What the step returned (for debugging and evals)
        level:   "DEFAULT" for success, "ERROR" for failures
    """
    span.end(output=output or {}, level=level)


# ---------------------------------------------------------------------------
# DECORATOR
# Instead of manually calling create_span / end_span inside every agent
# function, you can use this decorator to wrap the whole function.
# It opens a span before the function runs and closes it after — even if
# the function throws an error.
#
# Usage:
#   @trace_agent_call("flight-agent")
#   async def run_flight_agent(trace, payload):
#       ...
#
# The decorated function must accept `trace` as its first argument so the
# decorator can nest the span under the right parent trace.
# ---------------------------------------------------------------------------
def trace_agent_call(agent_name: str):
    """
    Decorator — wrap any async agent function with a Langfuse span.

    Automatically:
      - Opens a span when the function is called
      - Records the output when it succeeds
      - Records the error and marks the span ERROR if it raises
      - Closes the span either way
    """
    def decorator(func):
        @wraps(func)  # preserves the original function's name and docstring
        async def wrapper(trace, *args, **kwargs):
            # Open a span for this agent call
            span = create_span(trace, name=agent_name, input={"args": str(args)})
            try:
                result = await func(trace, *args, **kwargs)
                # Success — record what came back
                end_span(span, output={"result": str(result)})
                return result
            except Exception as e:
                # Failure — record the error so it shows up red in Langfuse
                end_span(span, output={"error": str(e)}, level="ERROR")
                raise  # re-raise so the caller still sees the exception
        return wrapper
    return decorator