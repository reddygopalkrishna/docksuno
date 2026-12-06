import json
import logging
from types import SimpleNamespace
from docksuno import deployment_observability as obs


def test_interleaved_tool_outcomes_are_timed_without_private_values(monkeypatch, caplog):
    clock = iter([1., 2., 3., 5.])
    monkeypatch.setattr(obs.time, 'perf_counter', lambda: next(clock))
    caplog.set_level(logging.INFO, logger='docksuno.agent_tools')
    tool = SimpleNamespace(name='inspect_receipt')
    shared_state = {}
    first = SimpleNamespace(function_call_id='first', state=shared_state)
    second = SimpleNamespace(function_call_id='second', state=shared_state)
    private = {'token':'private-value', 'transcript':'untrusted-worker-speech'}
    assert obs.before_tool(tool, private, first) is None
    assert obs.before_tool(tool, private, second) is None
    assert obs.after_tool(tool, private, first, {'receipt':private}) is None
    assert obs.after_tool(tool, private, second, {'error':'private failure details'}) is None
    events = [json.loads(record.message) for record in caplog.records]
    assert [(e['outcome'],e['latency_ms']) for e in events] == [('ok',2000.0),('rejected',3000.0)]
    assert all('private' not in record.message and 'untrusted' not in record.message for record in caplog.records)
    assert all(value is None for value in shared_state.values())


def test_supervisor_callbacks_preserve_error_and_read_only_surface(caplog):
    from docksuno.agents import create_supervisor_agent
    caplog.set_level(logging.WARNING, logger='docksuno.agent_tools')
    agent = obs.attach_tool_logging(create_supervisor_agent())
    assert {tool.__name__ for tool in agent.tools} == {'list_pending_receipts','inspect_receipt','open_revision_review'}
    context = SimpleNamespace(function_call_id='failure',state={})
    tool = SimpleNamespace(name='inspect_receipt')
    assert agent.on_tool_error_callback(tool, {}, context, ValueError('secret error content')) is None
    event = json.loads(caplog.records[-1].message)
    assert event['outcome']=='error' and event['error_type']=='ValueError'
    assert event['latency_ms'] is None and 'secret' not in caplog.records[-1].message
