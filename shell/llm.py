# =============================================================================
# shell/llm.py — LLM Abstraction Layer
# =============================================================================
#
# WHAT THIS FILE DOES:
# This is the single place in the entire shell where we talk to an LLM.
# Every app (Travel Planner, DeskMate, Shopping Agent) calls the functions
# here instead of calling OpenAI, Groq, or Gemini directly.
#
# WHY THIS MATTERS:
# Without this layer, each app is hardwired to one LLM provider. If Groq
# goes down, or OpenAI raises prices, or you want to test a new model,
# you'd have to change code in every app. With this layer, you change
# one environment variable and all apps instantly switch providers.
#
# THE TOOL: LiteLLM
# LiteLLM is a Python library that gives every LLM provider the same
# interface. You call litellm.completion() the same way whether you're
# using GPT-4, Claude, Gemini, or Groq. It translates your call into
# whatever format that provider expects.
#
# ANALOGY:
# Think of LiteLLM like a universal power adapter. Your laptop (the app)
# always plugs into the same adapter (LiteLLM). The adapter handles
# whether the wall socket is US, UK, or EU (OpenAI, Groq, Gemini).
# =============================================================================

import os
import logging
import litellm
from litellm import completion, acompletion
from typing import Optional

# -----------------------------------------------------------------------------
# CONFIGURATION
# -----------------------------------------------------------------------------
# LiteLLM reads your API keys from environment variables automatically.
# You don't need to pass them in code — just set them in your .env file.
#
# Examples:
#   OPENAI_API_KEY=sk-...
#   GROQ_API_KEY=gsk_...
#   ANTHROPIC_API_KEY=sk-ant-...
#
# The MODEL env variable lets you switch providers without touching code.
# Default is Groq's llama model (fast and free tier available).
# -----------------------------------------------------------------------------
DEFAULT_MODEL = os.environ.get("LLM_MODEL", "groq/llama-3.1-8b-instant")

# Turn on LiteLLM's built-in logging so you can see every call in the terminal
# during development. Set to False in production (Langfuse handles that).
litellm.set_verbose = os.environ.get("LLM_VERBOSE", "false").lower() == "true"

# LiteLLM logs every call at INFO ("LiteLLM completion() model=..."), which
# floods production logs. Default its logger to WARNING so only problems show.
# Set LITELLM_LOG=INFO (or DEBUG) to see per-call logs while debugging.
_litellm_level = getattr(
    logging, os.environ.get("LITELLM_LOG", "WARNING").upper(), logging.WARNING
)
logging.getLogger("LiteLLM").setLevel(_litellm_level)


# -----------------------------------------------------------------------------
# Only send temperature when the caller set it. Some providers (e.g. current
# Claude models) return a 400 for any non-default temperature.
# -----------------------------------------------------------------------------
def _sampling_kwargs(temperature: Optional[float]) -> dict:
    return {} if temperature is None else {"temperature": temperature}


# -----------------------------------------------------------------------------
# SYNCHRONOUS CALL
# Use this when you don't need streaming and just want the full response back.
# -----------------------------------------------------------------------------
def llm_call(
    messages: list[dict],
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: int = 1024,
) -> str:
    """
    Make a synchronous LLM call and return the response text.

    Args:
        messages:    List of {"role": "user/system/assistant", "content": "..."}
                     This is the standard chat format all LLMs use.
        model:       Override the default model for this specific call.
                     e.g. "openai/gpt-4o" or "anthropic/claude-3-5-sonnet"
                     Leave as None to use the LLM_MODEL env variable.
        temperature: None (default) = don't send it; use the provider's default.
                     Some models (e.g. current Claude models) reject any
                     non-default temperature with a 400, so only set this
                     for models that accept it.
                     0.0 = deterministic (good for evals), 1.0 = creative
        max_tokens:  Maximum length of the response. 1024 ≈ ~750 words.

    Returns:
        The LLM's response as a plain string.

    Example:
        response = llm_call([
            {"role": "system", "content": "You are a travel planner."},
            {"role": "user", "content": "Find me flights to Paris."}
        ])
    """
    response = completion(
        model=model or DEFAULT_MODEL,
        messages=messages,
        **_sampling_kwargs(temperature),
        max_tokens=max_tokens,
    )

    # LiteLLM returns a response object — we extract just the text content
    return response.choices[0].message.content


# -----------------------------------------------------------------------------
# ASYNCHRONOUS CALL
# Use this inside FastAPI endpoints and async agent functions.
# async/await lets FastAPI handle multiple requests at the same time
# instead of waiting for one LLM call to finish before starting the next.
# -----------------------------------------------------------------------------
async def llm_call_async(
    messages: list[dict],
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: int = 1024,
) -> str:
    """
    Make an async LLM call — use this inside FastAPI endpoints and agents.

    Same args as llm_call() above. The only difference is you call it with
    `await`:

        response = await llm_call_async(messages)

    Use this version in:
      - FastAPI route handlers (they're async by default)
      - Any function defined with `async def`
      - Sub-agent functions in the travel planner
    """
    response = await acompletion(
        model=model or DEFAULT_MODEL,
        messages=messages,
        **_sampling_kwargs(temperature),
        max_tokens=max_tokens,
    )

    return response.choices[0].message.content


# -----------------------------------------------------------------------------
# STREAMING CALL
# Use this when you want to show the response word-by-word in the UI
# instead of waiting for the full response before displaying anything.
# The travel planner uses WebSockets for this — this function feeds that stream.
# -----------------------------------------------------------------------------
async def llm_call_stream(
    messages: list[dict],
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: int = 1024,
):
    """
    Stream an LLM response token by token.

    Instead of returning a string, this is a generator — you iterate over
    it to get chunks of text as they arrive from the LLM.

    Example:
        async for chunk in llm_call_stream(messages):
            await websocket.send_text(chunk)

    This is what makes the UI feel like the agent is "typing" in real time.
    """
    response = await acompletion(
        model=model or DEFAULT_MODEL,
        messages=messages,
        **_sampling_kwargs(temperature),
        max_tokens=max_tokens,
        stream=True,  # tells LiteLLM to stream the response
    )

    # Yield each chunk of text as it arrives
    async for chunk in response:
        # Each chunk may or may not have content — check before yielding
        content = chunk.choices[0].delta.content
        if content:
            yield content


# -----------------------------------------------------------------------------
# HELPER: build a simple message list
# A convenience function so callers don't have to construct the message
# dict format by hand every time.
# -----------------------------------------------------------------------------
def build_messages(system_prompt: str, user_message: str) -> list[dict]:
    """
    Build a standard messages list from a system prompt and user message.

    Args:
        system_prompt:  Instructions for the LLM (what role it plays,
                        what format to respond in, what rules to follow)
        user_message:   The actual request from the user or another agent

    Returns:
        A messages list ready to pass into any llm_call function.

    Example:
        messages = build_messages(
            system_prompt="You are a flight search agent. Return JSON only.",
            user_message="Find flights from SFO to JFK on Dec 15"
        )
        response = await llm_call_async(messages)
    """
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]