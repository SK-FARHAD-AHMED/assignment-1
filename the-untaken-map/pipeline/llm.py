"""One small wrapper around the Claude API used by every stage.

- Streams responses (long scripts would otherwise hit HTTP timeouts).
- Optional web search (Claude searches and reads sources itself).
- Optional JSON output that is guaranteed to match a schema.
- Server-side fallback: if the model declines a request for policy reasons,
  the API retries it on a fallback model automatically.
- Logs the cost of every call to data/costs.csv.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile

import anthropic

from .common import config, log, record_cost

# USD per million tokens (Claude Opus 5.5). Used only for the cost log.
PRICE_IN, PRICE_OUT, PRICE_CACHE_READ = 4.00, 20.00, 0.20
PRICE_WEB_SEARCH = 10.00 / 1000  # per search

FALLBACK_BETA = "server-side-fallback-2026-07-01"

_client: anthropic.Anthropic | None = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from .env
    return _client


class ClaudeError(RuntimeError):
    pass


def ask(
    prompt: str,
    *,
    system: str = "",
    effort: str = "high",
    web_search: bool = False,
    max_searches: int | None = None,
    json_schema: dict | None = None,
    max_tokens: int = 64000,
    label: str = "call",
) -> str | dict:
    """Send one prompt to Claude. Returns text, or a dict when json_schema is given."""
    cfg = config()["claude"]
    if cfg.get("backend", "plan") != "api":
        return _ask_plan(prompt, system=system, effort=effort, web_search=web_search,
                         json_schema=json_schema, label=label)
    output_config: dict = {"effort": effort}
    if json_schema:
        output_config["format"] = {"type": "json_schema", "schema": json_schema}

    kwargs: dict = dict(
        model=cfg["model"],
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
        output_config=output_config,
        betas=[FALLBACK_BETA],
        fallbacks="default",
    )
    if system:
        kwargs["system"] = system
    if web_search:
        kwargs["tools"] = [{
            "type": "web_search_20260318",
            "name": "web_search",
            "max_uses": max_searches or cfg["max_web_searches"],
        }]

    messages = kwargs["messages"]
    resp = None
    for _ in range(6):  # resume server-side tool loops that pause
        try:
            with client().beta.messages.stream(**kwargs) as stream:
                resp = stream.get_final_message()
        except anthropic.AuthenticationError:
            raise ClaudeError("Claude API key missing or wrong. Check ANTHROPIC_API_KEY in .env")
        except anthropic.RateLimitError:
            raise ClaudeError("Claude rate limit hit even after retries. Wait a few minutes and re-run.")
        except anthropic.APIStatusError as e:
            raise ClaudeError(f"Claude API error {e.status_code}: {e.message}")
        except anthropic.APIConnectionError:
            raise ClaudeError("Could not reach the Claude API. Check your internet connection.")

        _log_cost(resp, label)
        if resp.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": resp.content})
        if getattr(resp, "container", None):
            kwargs["container"] = resp.container.id
    else:
        raise ClaudeError("Claude kept pausing; giving up after 6 resumes.")

    if resp.stop_reason == "refusal":
        cat = resp.stop_details.category if resp.stop_details else "unknown"
        raise ClaudeError(f"Claude declined this request (category: {cat}). Try rephrasing the topic.")
    if resp.stop_reason == "max_tokens":
        raise ClaudeError(f"Output was cut off at max_tokens={max_tokens} during '{label}'.")

    text = "".join(b.text for b in resp.content if b.type == "text").strip()
    if json_schema:
        return json.loads(text)
    return text


def _log_cost(resp, label: str) -> None:
    u = resp.usage
    tokens_in = (u.input_tokens or 0) + (getattr(u, "cache_creation_input_tokens", 0) or 0)
    cache_read = getattr(u, "cache_read_input_tokens", 0) or 0
    searches = 0
    stu = getattr(u, "server_tool_use", None)
    if stu is not None:
        searches = getattr(stu, "web_search_requests", 0) or 0
    usd = (tokens_in * PRICE_IN + cache_read * PRICE_CACHE_READ + u.output_tokens * PRICE_OUT) / 1e6
    usd += searches * PRICE_WEB_SEARCH
    record_cost("claude", label, usd, f"model={resp.model} in={tokens_in} out={u.output_tokens} searches={searches}")
    log(f"  Claude '{label}': {u.output_tokens} output tokens, {searches} searches, ~${usd:.3f}")


# ---------- Claude plan (subscription) through the Claude Code app, no API billing ----------

def claude_exe() -> str:
    exe = shutil.which("claude") or next(
        (x for x in (os.path.expanduser("~/.local/bin/claude"), "/usr/local/bin/claude",
                     "/usr/bin/claude") if os.path.exists(x)), None)
    if not exe:
        raise ClaudeError("Claude Code is not installed on the server. Send /update in Telegram (it installs it)")
    return exe


def plan_env() -> dict:
    """Environment for Claude Code that can only use the Claude plan, never the paid API."""
    env = dict(os.environ)
    for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        env.pop(k, None)
    env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = "64000"
    return env


def plan_error(msg: str) -> ClaudeError:
    low = msg.lower()
    if "login" in low or "api key" in low or "authenticat" in low:
        return ClaudeError("Claude is not logged in on the server. Run: ~/.local/bin/claude auth login --claudeai")
    if "limit" in low:
        return ClaudeError("Your Claude plan's usage limit is reached. It continues automatically "
                           "after the limit resets (usually within 5 hours).")
    return ClaudeError(msg[-600:])


def _ask_plan(prompt: str, *, system: str, effort: str, web_search: bool,
              json_schema: dict | None, label: str) -> str | dict:
    exe = claude_exe()
    cfg = config()["claude"]
    tools = "WebSearch,WebFetch" if web_search else ""
    cmd = [exe, "-p", "--output-format", "json", "--no-session-persistence",
           "--model", cfg.get("plan_model", cfg["model"]), "--effort", effort,
           "--tools", tools, "--strict-mcp-config"]
    if tools:
        cmd += ["--allowedTools", tools]
    if system:
        cmd += ["--append-system-prompt", system]
    if json_schema:
        cmd += ["--json-schema", json.dumps(json_schema)]
    env = plan_env()
    log(f"  Claude (your plan) '{label}'...")
    with tempfile.TemporaryDirectory() as tmp:
        try:
            r = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                               env=env, cwd=tmp, timeout=3600)
        except subprocess.TimeoutExpired:
            raise ClaudeError(f"Claude took over an hour on '{label}'. Try again later.")
    try:
        out = json.loads(r.stdout)
    except json.JSONDecodeError:
        out = {"is_error": True, "result": (r.stdout or r.stderr)[-800:]}
    if out.get("is_error") or r.returncode != 0:
        e = plan_error(str(out.get("result") or r.stderr))
        raise ClaudeError(f"Claude failed on '{label}': {e}")
    record_cost("claude-plan", label, 0.0, "included in Claude plan")
    if json_schema:
        data = out.get("structured_output")
        if data is None:
            data = json.loads(out.get("result", ""))
        return data
    return (out.get("result") or "").strip()
