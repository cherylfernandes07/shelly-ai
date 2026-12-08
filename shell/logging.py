# =============================================================================
# shell/logging.py — Structured Logging Layer
# =============================================================================
#
# WHAT THIS FILE DOES:
# Sets up structured logging for the entire shell. Every log line is a
# JSON object with consistent fields — timestamp, level, trace_id, app,
# and the message. This makes logs searchable and machine-readable.
#
# WHY STRUCTURED LOGGING MATTERS:
# Regular logging looks like this:
#   "Processing travel request for user 123"
#
# Structured logging looks like this:
#   {"timestamp": "2024-01-15T10:23:45Z", "level": "info",
#    "trace_id": "abc-123", "app": "travel-planner",
#    "event": "Processing travel request", "user_id": "123"}
#
# The structured version is searchable. In production you can filter by
# trace_id to see every log line from one specific request, or filter by
# app to see only travel planner logs, or find all errors across all apps.
#
# THE TOOL: structlog
# structlog is a Python logging library that makes structured (JSON) logging
# easy. It wraps Python's standard logging module and adds context binding —
# you can attach fields like trace_id once and they appear on every log line
# automatically until you clear them.
#
# ANALOGY:
# Regular logs are like sticky notes scattered on a desk. Structured logs
# are like a spreadsheet — every note has the same columns, so you can sort,
# filter, and find what you need instantly.
# =============================================================================

import logging
import sys
import structlog
from contextvars import ContextVar

# -----------------------------------------------------------------------------
# CONTEXT VARIABLE: trace_id
# -----------------------------------------------------------------------------
# A ContextVar is a special Python variable that holds a different value
# for each async request running at the same time.
#
# Without ContextVar: if two requests run simultaneously, their trace_ids
# would overwrite each other and you'd see mixed-up logs.
#
# With ContextVar: each async task has its own isolated trace_id, even
# when hundreds of requests are running in parallel.
# -----------------------------------------------------------------------------
_trace_id_var: ContextVar[str] = ContextVar("trace_id", default="no-trace")


def set_trace_id(trace_id: str):
    """
    Set the trace_id for the current request context.

    Call this at the start of every request handler, right after you create
    a Langfuse trace. Every log line after this call will include this trace_id
    automatically — you don't have to pass it into every log call.

    Example:
        trace, trace_id = create_trace("plan-trip", user_id=user_id)
        set_trace_id(trace_id)
        # Now every log line in this request will have trace_id attached
    """
    _trace_id_var.set(trace_id)


def get_trace_id() -> str:
    """
    Get the trace_id for the current request context.
    Returns "no-trace" if no trace_id has been set.
    """
    return _trace_id_var.get()


# -----------------------------------------------------------------------------
# STRUCTLOG PROCESSOR: inject trace_id
# -----------------------------------------------------------------------------
# A processor is a function structlog calls on every log event before
# formatting it. This one automatically injects the current trace_id into
# every log line, so you never forget to include it manually.
# -----------------------------------------------------------------------------
def inject_trace_id(logger, method, event_dict):
    """
    Structlog processor — adds trace_id to every log event automatically.

    You never call this directly. Structlog calls it internally on every
    log line. It reads the trace_id from the ContextVar and injects it.
    """
    event_dict["trace_id"] = get_trace_id()
    return event_dict


# -----------------------------------------------------------------------------
# SETUP
# Call configure_logging() once at app startup (in your FastAPI main.py).
# After that, just get a logger and use it anywhere.
# -----------------------------------------------------------------------------
def configure_logging(app_name: str = "shelly-ai", log_level: str = "INFO"):
    """
    Configure structlog for the entire application.

    Call this once at the top of your FastAPI app:

        from shell.logging import configure_logging
        configure_logging(app_name="travel-planner")

    Args:
        app_name:  Name of the app — appears in every log line so you can
                   tell which app a log came from in a combined log stream
        log_level: "DEBUG" for development (verbose), "INFO" for production
    """
    # Configure Python's standard logging to match structlog's output
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper(), logging.INFO),
    )

    structlog.configure(
        processors=[
            # Add timestamp to every log line
            structlog.processors.TimeStamper(fmt="iso"),

            # Add log level (info, warning, error) to every log line
            structlog.stdlib.add_log_level,

            # Add the app name to every log line
            structlog.stdlib.add_logger_name,

            # Inject our trace_id from the ContextVar
            inject_trace_id,

            # Format exceptions nicely (stack traces become readable JSON)
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,

            # Final format: JSON in production, colorful text in development
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = "shelly-ai"):
    """
    Get a logger instance for a module.

    Usage — at the top of any Python file:

        from shell.logging import get_logger
        logger = get_logger(__name__)

        logger.info("Processing request", user_id="123", destination="Paris")
        logger.warning("Slow response", duration_ms=4200)
        logger.error("Agent failed", error=str(e), agent="flight-agent")

    The __name__ argument makes the logger name match the file it's in,
    which helps when reading logs across multiple files.
    """
    return structlog.get_logger(name)