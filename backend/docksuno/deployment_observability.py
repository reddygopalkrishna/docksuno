"""Credential-safe structured tool events for the deployed supervisor only."""
import json
import logging
import time

logger = logging.getLogger('docksuno.agent_tools')


def _key(tool, tool_context):
    return 'temp:docksuno_tool_clock:' + str(tool_context.function_call_id or tool.name)


def before_tool(tool, args, tool_context):
    tool_context.state[_key(tool, tool_context)] = time.perf_counter()
    return None


def _finish(tool, tool_context, outcome, error_type=None):
    key = _key(tool, tool_context)
    started = tool_context.state.get(key)
    tool_context.state[key] = None
    event = {'severity': 'INFO' if outcome == 'ok' else 'WARNING',
             'event': 'adk_tool_outcome', 'tool': tool.name, 'outcome': outcome,
             'latency_ms': round((time.perf_counter() - started) * 1000, 2) if started is not None else None}
    if error_type:
        event['error_type'] = error_type
    # Never serialize tool arguments/results, exception messages, credentials or transcripts.
    logger.log(logging.INFO if outcome == 'ok' else logging.WARNING, json.dumps(event))


def after_tool(tool, args, tool_context, tool_response):
    failed = isinstance(tool_response, dict) and 'error' in tool_response
    _finish(tool, tool_context, 'rejected' if failed else 'ok')
    return None


def on_tool_error(tool, args, tool_context, error):
    _finish(tool, tool_context, 'error', type(error).__name__)
    return None  # Preserve ADK's original error behavior; do not suppress or authorize it.


def attach_tool_logging(agent):
    if any(getattr(agent, name) for name in ['before_tool_callback', 'after_tool_callback', 'on_tool_error_callback']):
        raise ValueError('Supervisor already has callbacks; compose them explicitly rather than overwrite')
    agent.before_tool_callback = before_tool
    agent.after_tool_callback = after_tool
    agent.on_tool_error_callback = on_tool_error
    return agent
