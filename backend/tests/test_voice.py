"""Transcript parser tests; these do NOT measure microphone/noise recognition."""
from copy import deepcopy
import pytest
from fastapi import HTTPException
from docksuno.voice import parse_transcript, voice_settings, apply_transcript, TranscriptRequest

@pytest.fixture
def receipt():
    return {"id": "test", "po_id": "4821", "revision": 1, "lines": [
        {"line_id": "tea", "sku": "TEA-100", "name": "Assam Tea", "expected": 100, "received": None, "damaged": None},
        {"line_id": "biscuits", "sku": "BIS-040", "name": "Butter Biscuits", "expected": 40, "received": None, "damaged": None},
    ]}

@pytest.mark.parametrize("text", [
    "Tea 98 received, 2 damaged",
    "Tea received 98 damaged 2",
    "Tea ninety eight received two damaged",
    "Tea 98 received five damaged wait two damaged",
    "Tea 98 received five damaged wait two",
    "Tea 98 aaye paanch damaged ruko do damaged",
    "Chai atthanave aaye do kharab",
    "चाय ९८ आए दो खराब",
    "టీ 98 వచ్చాయి రెండు డ్యామేజ్",
    "టీ ౯౮ వచ్చాయి రెండు డ్యామేజ్",
    "Tea tombhai enimidi vachayi rendu damaged",
    "Tea 98 vachayi aidu damaged kaadu rendu damaged",
])
def test_exact_count_variants(receipt, text):
    assert parse_transcript(text, receipt) == [{"line_id": "tea", "received": 98, "damaged": 2}]

@pytest.mark.parametrize("text", [
    "Tea 101 received 2 damaged", "Tea 98 received 99 damaged",
    "Tea -2 received zero damaged", "Tea 98.5 received 2 damaged",
    "Tea 98 or 99 received 2 damaged", "Tea around 98 received 2 damaged",
    "Tea 98 received", "Tea two damaged", "98 received two damaged",
    "Coffee 98 received two damaged", "PO 4822 Tea 98 received 2 damaged",
    "Tea 98 received 2 damaged 7", "Tea 98 received 2 damaged coffee 40 received zero damaged", "Coffee 40 received zero damaged Tea 98 received 2 damaged",
])
def test_uncertain_or_invalid_input_is_not_applied(receipt, text):
    with pytest.raises(ValueError): parse_transcript(text, receipt)


def test_multiline_same_utterance(receipt):
    result = parse_transcript("PO 4821 Tea 98 received five damaged. Wait Tea two damaged. Biscuits 40 received zero damaged.", receipt)
    assert result == [{"line_id": "tea", "received": 98, "damaged": 2}, {"line_id": "biscuits", "received": 40, "damaged": 0}]


def test_correction_preserves_other_counts(receipt):
    receipt["lines"][0].update(received=98, damaged=5)
    before = deepcopy(receipt)
    assert parse_transcript("Tea two damaged", receipt) == [{"line_id": "tea", "received": 98, "damaged": 2}]
    assert receipt == before


def test_single_line_can_omit_name(receipt):
    receipt["lines"] = receipt["lines"][:1]
    assert parse_transcript("98 received two damaged", receipt)[0]["damaged"] == 2


def test_native_not_configured_for_demo_project(monkeypatch):
    monkeypatch.setenv("GEMINI_LIVE_PROVIDER", "vertex")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "demo-docksuno")
    assert voice_settings()["configured"] is False
    assert voice_settings()["mode"] == "local"


def test_new_live_models_receive_explicit_audio_not_legacy_media():
    import asyncio
    from google.genai import types
    from google.adk.models.gemini_llm_connection import GeminiLlmConnection
    from docksuno.voice import _explicit_audio_connection

    calls = []
    class Session:
        async def send_realtime_input(self, **kwargs): calls.append(kwargs)

    async def exercise():
        original = GeminiLlmConnection(Session(), model_version="gemini-4-live")
        adapted = _explicit_audio_connection(original)
        blob = types.Blob(data=b"\x01\x02", mime_type="audio/pcm;rate=16000")
        await adapted.send_realtime(blob)
        await adapted.send_realtime(types.ActivityStart())
        await adapted.send_realtime(types.ActivityEnd())
        assert calls[0] == {"audio": blob}
        assert "activity_start" in calls[1]
        assert "activity_end" in calls[2]
        assert original.__class__ is GeminiLlmConnection

    asyncio.run(exercise())


def test_native_count_evidence_rejects_observed_telugu_disagreement(receipt):
    from docksuno.voice import count_evidence_error
    transcript = "టీమ్స్ 8 వచ్చాయి, 5 డ్యామేజ్ ఉన్నాయి. బిస్కెట్లు 40 వచ్చాయి, డ్యామేజ్ 0. ఈ లెక్కలు సేవ్ చెయ్."
    proposed = [{"line_id": "tea", "received": 95, "damaged": 5}, {"line_id": "biscuits", "received": 40, "damaged": 0}]
    assert count_evidence_error(proposed, receipt, transcript) is not None
    assert receipt["lines"][0]["received"] is None


def test_native_count_evidence_accepts_numbers_and_short_corrections(receipt):
    from docksuno.voice import count_evidence_error
    proposed = [{"line_id": "tea", "received": 98, "damaged": 5}, {"line_id": "biscuits", "received": 40, "damaged": 0}]
    assert count_evidence_error(proposed, receipt, "Tea ninety eight received, five damaged. Biscuits forty received, zero damaged.") is None
    receipt["lines"][0].update(received=98, damaged=5)
    correction = [{"line_id": "tea", "received": 98, "damaged": 2}]
    assert count_evidence_error(correction, receipt, "Tea two damaged") is None
    assert count_evidence_error(correction, receipt, "టీ రెండు డ్యామేజ్") is None
    assert count_evidence_error(correction, receipt, "") is not None


@pytest.mark.parametrize("text", [
    "For Assam Tea, received ninety-eight cartons, five damaged. For Butter Biscuits, received forty cartons, zero damaged.",
    "Tea 98 received, five damaged. Biscuits 40 received zero damaged. Save both counts.",
    "T98 received, five damaged. Biscuits 40 received zero damaged.",
    "Chai atthanave aaye paanch kharab. Biscuits chalis aaye zero damaged.",
    "టీ 98 వచ్చాయి ఐదు డ్యామేజ్ ఉన్నాయి. బిస్కెట్లు 40 వచ్చాయి సున్నా డ్యామేజ్ ఉన్నాయి.",
])
def test_native_grounded_line_count_variants(receipt, text):
    from docksuno.voice import count_evidence_error
    counts = [{"line_id": "tea", "received": 98, "damaged": 5}, {"line_id": "biscuits", "received": 40, "damaged": 0}]
    assert count_evidence_error(counts, receipt, text) is None


@pytest.mark.parametrize("text,proposals", [
    ("Tea 30 received two damaged. Biscuits 20 received five damaged.", [{"line_id": "tea", "received": 20, "damaged": 5}]),
    ("Tea 30 received two damaged.", [{"line_id": "tea", "received": 2, "damaged": 30}]),
    ("Tea 98 received five damaged milk 40 received zero damaged.", [{"line_id": "tea", "received": 40, "damaged": 5}]),
    ("98 received five damaged biscuits 40 received zero damaged.", [{"line_id": "tea", "received": 98, "damaged": 5}]),
    ("Tea 98 received five damaged wait two damaged.", [{"line_id": "tea", "received": 98, "damaged": 5}]),
    ("Tea maybe 98 received two damaged.", [{"line_id": "tea", "received": 98, "damaged": 2}]),
])
def test_native_ambiguous_or_swapped_fields_need_clarification(receipt, text, proposals):
    from docksuno.voice import count_evidence_error
    assert count_evidence_error(proposals, receipt, text) is not None


def test_native_negation_is_bound_to_corrected_field(receipt):
    from docksuno.voice import count_evidence_error
    text = "Tea five received, two damaged, not five."
    assert count_evidence_error([{"line_id": "tea", "received": 5, "damaged": 2}], receipt, text) is None
    assert count_evidence_error([{"line_id": "tea", "received": 5, "damaged": 5}], receipt, text) is not None


@pytest.mark.parametrize("text", [
    "Assam Tea 98 cartons, 5 cartons damaged. Butter Biscuits 40 cartons, zero damaged. ఈ లెక్కలు సేవ్ చెయ్.",
    "Tea 98 cartons damaged five. Biscuits 40 boxes damaged zero.",
    "Assam Tea98 cartons, five damaged. Butter Biscuits40 cartons, zero damaged.",
    "AssamTea98 cartons, five damaged. ButterBiscuits40 cartons, zero damaged.",
    "టీ 98 కార్టన్స్, ఐదు కార్టన్స్ డ్యామేజ్. బిస్కెట్లు 40 కార్టన్స్, సున్నా డ్యామేజ్. ఈ లెక్కలు సేవ్ చెయ్.",
    "టీ 98 కార్టన్లు వచ్చాయి, ఐదు దెబ్బతిన్నాయి. బిస్కెట్లు 40 పెట్టెలు వచ్చాయి, సున్నా దెబ్బతిన్నాయి.",
    "అస్సాం టీ 98 కార్టన్స్ వచ్చాయి, ఐదు కార్టన్స్ డ్యామేజ్, బటర్ బిస్కెట్లు 40 కార్టన్స్ వచ్చాయి, జీరో డ్యామేజ్. ఈ లెక్కలు సేవ్ చెయ్.",
    "టీ 98 పెట్టెలు ఐదు దెబ్బతిన్నాయి. బిస్కెట్లు 40 పెట్టెలు సున్నా దెబ్బతిన్నాయి. సరిచేసి సేవ్ చెయ్.",
])
def test_native_receiving_shorthand_and_telugu_units(receipt, text):
    from docksuno.voice import count_evidence_error
    counts = [{"line_id": "tea", "received": 98, "damaged": 5}, {"line_id": "biscuits", "received": 40, "damaged": 0}]
    assert count_evidence_error(counts, receipt, text) is None


@pytest.mark.parametrize("text,received,damaged", [
    ("Tea 98 five damaged", 98, 5),  # No unit qualifies the unlabeled total.
    ("Tea 98 cartons five damaged seven", 98, 5),
    ("Tea expected 98 cartons five damaged", 98, 5),
    ("Tea 98 cartons milk five damaged", 98, 5),
    ("Tea five cartons 98 damaged", 5, 98),
    ("Tea damaged 98 cartons five cartons", 98, 5),
    ("Tea not 98 cartons five damaged", 98, 5),
    ("Tea 98 cartons five damaged not five", 98, 5),
    ("టీ 98 కార్టన్స్ ఐదు డ్యామేజ్. ఈ పాలు సేవ్ చెయ్", 98, 5),
    ("Milk 98 cartons five damaged", 98, 5),
    ("teapot98 cartons five damaged", 98, 5),
    ("TEA-10098 cartons five damaged", 98, 5),
])
def test_native_shorthand_rejects_unsupported_or_ambiguous_totals(receipt, text, received, damaged):
    from docksuno.voice import count_evidence_error
    assert count_evidence_error([{"line_id": "tea", "received": received, "damaged": damaged}], receipt, text) is not None


def test_native_shorthand_negation_can_only_retain_saved_received_total(receipt):
    from docksuno.voice import count_evidence_error
    counts = [{"line_id": "tea", "received": 98, "damaged": 2}]
    text = "Assam Tea 98 cartons, two damaged, not five."
    assert count_evidence_error(counts, receipt, text) is not None
    receipt["lines"][0].update(received=98, damaged=5)
    assert count_evidence_error(counts, receipt, text) is None
    assert count_evidence_error([{"line_id": "tea", "received": 99, "damaged": 2}], receipt, text.replace("98", "99")) is not None


@pytest.mark.parametrize("text", [
    "असम चाय अट्ठानवे कार्टन मिले पांच खराब. बटर बिस्कुट चालीस कार्टन मिले शून्य खराब. ये गिनती सेव करो",
    "ಅಸ್ಸಾಂ ಟೀ ತೊಂಬತ್ತೆಂಟು ಕಾರ್ಟನ್ ಬಂದಿವೆ ಐದು ಹಾಳಾಗಿವೆ. ಬಟರ್ ಬಿಸ್ಕತ್ತುಗಳು ನಲವತ್ತು ಪೆಟ್ಟಿಗೆಗಳು ಬಂದಿವೆ ಸೊನ್ನೆ ಹಾಳಾಗಿವೆ. ಈ ಲೆಕ್ಕಗಳನ್ನು ಉಳಿಸಿ",
    "Assam Tea received digits nine eight cartons five damaged. Butter Biscuits received digits four zero cartons zero damaged.",
    "టీ వచ్చినవి అంకెలుగా తొమ్మిది ఎనిమిది కార్టన్స్ ఐదు డ్యామేజ్. బిస్కెట్లు వచ్చినవి అంకెలుగా నాలుగు సున్నా కార్టన్స్ సున్నా డ్యామేజ్.",
])
def test_regional_counts_and_explicit_digit_repeat(receipt, text):
    from docksuno.voice import count_evidence_error
    counts = [{"line_id": "tea", "received": 98, "damaged": 5}, {"line_id": "biscuits", "received": 40, "damaged": 0}]
    assert count_evidence_error(counts, receipt, text) is None


def test_hindi_actual_native_save_command_is_exactly_scoped(receipt):
    from docksuno.voice import count_evidence_error
    counts = [{"line_id": "tea", "received": 98, "damaged": 5}, {"line_id": "biscuits", "received": 40, "damaged": 0}]
    # Actual quiet native ASR output from the first Hindi locale matrix case.
    text = "Assam Tea 98 कार्टन मिले, 5 खराब। Butter Biscuits 40 कार्टन मिले, 0 खराब। यह गिनती सेव करो।"
    assert count_evidence_error(counts, receipt, text) is None
    assert count_evidence_error(counts, receipt, text.replace("यह गिनती", "यह milk 12 गिनती")) is not None
    assert count_evidence_error(counts, receipt, text.replace("यह गिनती", "यह दूध गिनती")) is not None


def test_unclear_telugu_correction_requests_short_repeat_without_inventing(receipt):
    from docksuno.voice import count_evidence_error
    receipt["lines"][0].update(received=98, damaged=5)
    receipt["lines"][1].update(received=40, damaged=0)
    counts = [{"line_id": "tea", "received": 98, "damaged": 2}]
    actual = "ఆగండి, Assam Tea డ్యామేజ్డ్ రెండు మాత్రమే, టైప్ కాదు. టీ వచ్చినవి 98, బిస్కెట్లు 40 వచ్చాయి. జీరో డ్యామేజ్. సరిచేసి సేవ్ చెయ్."
    error = count_evidence_error(counts, receipt, actual)
    assert error and "only the full item name and final damaged count" in error
    assert receipt["lines"][0]["damaged"] == 5
    assert count_evidence_error(counts, receipt, "Assam Tea రెండు డ్యామేజ్.") is None
    assert count_evidence_error([{"line_id": "tea", "received": 99, "damaged": 2}], receipt, "Assam Tea రెండు డ్యామేజ్.") is not None


@pytest.mark.parametrize("damage_word", ["డ్యామేజ్", "డ్యామేజ్డ్"])
def test_telugu_damage_only_native_alias_keeps_saved_received(receipt, damage_word):
    from docksuno.voice import count_evidence_error
    receipt["lines"][0].update(received=98, damaged=5)
    counts = [{"line_id": "tea", "received": 98, "damaged": 2}]
    text = f"Assam Tea రెండు {damage_word}."
    assert count_evidence_error(counts, receipt, text) is None
    assert count_evidence_error([{**counts[0], "received": 99}], receipt, text) is not None
    assert count_evidence_error(counts, receipt, text + " టైప్ కాదు.") is not None
    receipt["lines"][0].update(received=None, damaged=None)
    assert count_evidence_error(counts, receipt, text) is not None


def test_worker_repeats_are_recorded_without_model_calls_and_never_guessed(receipt):
    from docksuno.voice import ReceivedRepeatCheck
    tracker = ReceivedRepeatCheck()
    text = "Assam Tea 98 cartons వచ్చాయి, 5 cartons damaged. Butter Biscuits 40 cartons వచ్చాయి, 0 damaged. ఈ లెక్కలు సేవ్ చెయ్."
    proposals = [{"line_id": "tea", "received": 98, "damaged": 5}, {"line_id": "biscuits", "received": 40, "damaged": 0}]
    assert tracker.observe_transcript(text, receipt, 1)
    assert tracker.observe_transcript(text, receipt, 1)  # Duplicate final event, not a second worker utterance.
    assert tracker.check(proposals, receipt, 1) == {"tea": 98, "biscuits": 40}
    assert tracker.observe_transcript(text, receipt, 2)
    assert tracker.check(proposals, receipt, 2) == {}
    assert receipt["lines"][0]["received"] is None
    receipt["revision"] += 1
    assert tracker.observe_transcript(text, receipt, 3)
    assert tracker.check(proposals, receipt, 3) == {"tea": 98, "biscuits": 40}
    assert not tracker.observe_transcript(text.replace("Butter Biscuits", "unknown milk"), receipt, 4)
    assert not tracker.observe_transcript(text.replace("98", "maybe98"), receipt, 4)
    assert tracker.check(proposals, receipt, 3) == {"tea": 98, "biscuits": 40}


@pytest.mark.parametrize("carton_unit", ["ಕಾರ್ಟನ್", "ಕಾರಟನ್"])
def test_exact_kannada_biscuit_variant_does_not_match_unknown_product_names(receipt, carton_unit):
    from docksuno.voice import count_evidence_error
    proposals = [{"line_id": "tea", "received": 98, "damaged": 5}, {"line_id": "biscuits", "received": 40, "damaged": 0}]
    text = "ಅಸ್ಸಾಂ ಟೀ 98 ಕಾರ್ಟನ್ ಬಂದಿವೆ, 5 ಹಾಳಾಗಿವೆ. ಬಟರ್ ಬಿಸ್ಕೆತ್ತುಗಳು 40 ಪೆಟ್ಟಿಗೆಗಳು ಬಂದಿವೆ, 0 ಹಾಳಾಗಿವೆ. ಈ ಲೆಕ್ಕಗಳನ್ನು ಉಳಿಸಿ."
    text = text.replace("ಕಾರ್ಟನ್", carton_unit)
    assert count_evidence_error(proposals, receipt, text) is None
    assert count_evidence_error(proposals, receipt, text.replace(carton_unit, carton_unit + "XYZ")) is not None
    assert count_evidence_error(proposals, receipt, text.replace("98", "90")) is not None
    assert count_evidence_error(proposals, receipt, text.replace("ಬಿಸ್ಕೆತ್ತುಗಳು", "ಬಿಸ್ಕೆತ್ತುಗಳುಹೊಸ")) is not None
    assert count_evidence_error(proposals, receipt, text.replace("ಬಿಸ್ಕೆತ್ತುಗಳು", "milk")) is not None


@pytest.mark.parametrize("product", ["Butter Biscuits ಗಳು", "Butter Biscuitsಗಳು", "ಬಟರ್ ಬಿಸ್ಕೆತ್ತುಗಳು ಗಳು"])
def test_kannada_plural_is_scoped_to_known_product_boundary(receipt, product):
    from docksuno.voice import count_evidence_error
    counts = [{"line_id": "biscuits", "received": 40, "damaged": 0}]
    text = f"{product} 40 ಪೆಟ್ಟಿಗೆಗಳು ಬಂದಿವೆ, 0 ಹಾಳಾಗಿವೆ. ಈ ಲೆಕ್ಕಗಳನ್ನು ಉಳಿಸಿ."
    assert count_evidence_error(counts, receipt, text) is None
    assert count_evidence_error(counts, receipt, text.replace(product, "unknown milk ಗಳು")) is not None
    assert count_evidence_error(counts, receipt, text.replace(product, "Butter Biscuitsಗಳುಹೊಸ")) is not None
    assert count_evidence_error([{**counts[0], "received": 39}], receipt, text) is not None


def test_received_repeat_never_coerces_conflicting_numbers(receipt):
    from docksuno.voice import ReceivedRepeatCheck
    check = ReceivedRepeatCheck()
    p90 = [{"line_id": "tea", "received": 90, "damaged": 5}]
    p98 = [{"line_id": "tea", "received": 98, "damaged": 5}]
    assert check.check(p90, receipt, 1) == {"tea": 90}
    assert check.check(p90, receipt, 1) == {"tea": 90}  # A model retry is not a worker repeat.
    assert check.check(p98, receipt, 2) == {"tea": 98}  # Conflict: nothing is silently corrected.
    assert check.check(p98, receipt, 3) == {}
    assert receipt["lines"][0]["received"] is None  # Check does not mutate workflow state.
    receipt["revision"] += 1
    assert check.check(p98, receipt, 4) == {"tea": 98}  # Concurrent edit invalidates prior check.


@pytest.mark.parametrize("tool_timing", ["first_utterance", "after_second_utterance"])
def test_regional_repeat_guard_requires_actual_second_worker_utterance(receipt, monkeypatch, tool_timing):
    import asyncio
    from types import SimpleNamespace
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from docksuno.voice import router
    checks, writes = [], []
    class Service:
        def get_receipt(self, _): return deepcopy(receipt)
        def update_lines(self, *args): writes.append(args); return deepcopy(receipt)
    class Client:
        def __init__(self, **kwargs): self.aio = self
        async def aclose(self): pass
    class Runner:
        def __init__(self, **kwargs): self.agent = kwargs["agent"]
        async def close(self): pass
        async def run_live(self, **kwargs):
            base = dict(error_code=None, error_message=None, input_transcription=None, output_transcription=None, content=None, interrupted=False, turn_complete=False)
            tool = SimpleNamespace(name="propose_counts")
            args = {"expected_revision": 1, "line_id": "tea", "received": 98, "damaged": 5}
            spoken = SimpleNamespace(text="Tea 98 received five damaged", finished=True)
            yield SimpleNamespace(**{**base, "input_transcription": spoken})
            if tool_timing == "first_utterance":
                checks.append(await self.agent.before_tool_callback(tool, args, None))
                checks.append(await self.agent.before_tool_callback(tool, args, None))
            else:
                # The model asks conversationally without invoking a count tool.
                # Both actual worker utterances must still count as evidence.
                yield SimpleNamespace(**{**base, "output_transcription": SimpleNamespace(text="Repeat the received total.", finished=True)})
            assert not writes
            yield SimpleNamespace(**{**base, "input_transcription": spoken})
            checks.append(await self.agent.before_tool_callback(tool, args, None))
            if checks[-1] is None:
                next(t for t in self.agent.tools if t.__name__ == "propose_counts")(**args)
            yield SimpleNamespace(**{**base, "turn_complete": True})
            await asyncio.Future()
    monkeypatch.setattr("docksuno.voice.get_service", lambda: Service())
    monkeypatch.setattr("docksuno.voice.voice_settings", lambda: {"configured": True, "provider": "developer", "model": "test-live"})
    monkeypatch.setattr("google.genai.Client", Client)
    monkeypatch.setattr("google.adk.runners.Runner", Runner)
    app = FastAPI(); app.include_router(router)
    messages = []
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live/test") as ws:
            ws.send_json({"type": "auth", "token": "operator-demo", "locale": "te-IN"})
            while not messages or messages[-1].get("type") != "turn_complete": messages.append(ws.receive_json())
            ws.send_json({"type": "end"})
    if tool_timing == "first_utterance":
        assert checks[0]["code"] == "repeat_received_count"
        assert "Normal number speech is valid" in checks[0]["error"]
        assert "individual digits are optional" in checks[0]["error"]
        assert checks[1]["status"] == 422
        assert any(m.get("code") == "repeat_received_count" for m in messages)
    assert checks[-1] is None and len(writes) == 1


@pytest.mark.parametrize("locale", ["fr-FR", "", {"code": "te-IN"}])
def test_native_locale_rejects_unknown_or_unvalidated_values(monkeypatch, locale):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from docksuno.voice import router
    app = FastAPI(); app.include_router(router)
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live/test") as ws:
            ws.send_json({"type": "auth", "token": "operator-demo", "locale": locale})
            assert ws.receive_json()["code"] == "unsupported_locale"


@pytest.mark.parametrize("locale,speech_code", [("en-IN", "en-IN"), ("hi-IN", "hi-IN"), ("te-IN", "te-IN"), ("kn-IN", "kn")])
def test_native_selected_locale_reaches_prompt_and_supported_sdk_config(receipt, monkeypatch, locale, speech_code):
    import asyncio
    from types import SimpleNamespace
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from docksuno.voice import router
    class Service:
        def get_receipt(self, _): return deepcopy(receipt)
    class Client:
        def __init__(self, **kwargs): self.aio = self
        async def aclose(self): pass
    class Runner:
        def __init__(self, **kwargs):
            assert locale in kwargs["agent"].instruction
            assert "For a damage-only correction, fetch the current receipt and carry forward its already saved received total" in kwargs["agent"].instruction
            if locale != "en-IN":
                assert "Normal number speech such as 'ninety eight' is valid" in kwargs["agent"].instruction
                assert "After every new valid count utterance, including a matching repeat, call the count tool again" in kwargs["agent"].instruction
                assert "only an optional clarification aid, never an extra requirement" in kwargs["agent"].instruction
        async def close(self): pass
        async def run_live(self, **kwargs):
            config = kwargs["run_config"]
            assert config.speech_config.language_code == speech_code
            assert config.input_audio_transcription.language_codes is None  # Developer SDK rejects this field.
            yield SimpleNamespace(error_code=None, error_message=None, input_transcription=None, output_transcription=None, content=None, interrupted=False, turn_complete=True)
            await asyncio.Future()
    monkeypatch.setattr("docksuno.voice.get_service", lambda: Service())
    monkeypatch.setattr("docksuno.voice.voice_settings", lambda: {"configured": True, "provider": "developer", "model": "test-live"})
    monkeypatch.setattr("google.genai.Client", Client)
    monkeypatch.setattr("google.adk.runners.Runner", Runner)
    app = FastAPI(); app.include_router(router)
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live/test") as ws:
            ws.send_json({"type": "auth", "token": "operator-demo", "locale": locale})
            assert ws.receive_json()["locale"] == locale
            assert ws.receive_json()["locale"] == locale
            assert ws.receive_json()["type"] == "turn_complete"
            ws.send_json({"type": "end"})


def test_input_evidence_preserves_finalized_segments_and_finished_only_repeats():
    from docksuno.voice import InputEvidence
    evidence = InputEvidence()
    assert evidence.observe("Tea 98 received ", False)
    assert not evidence.observe("five damaged.", False)
    assert not evidence.observe("Tea 98 received five damaged.", True)
    assert not evidence.observe("Biscuits 40 received zero damaged.", True)
    assert evidence.text == "Tea 98 received five damaged. Biscuits 40 received zero damaged."
    evidence.response()
    assert evidence.observe("Tea 98 received two damaged.", True)
    assert evidence.text == "Tea 98 received two damaged."


@pytest.mark.parametrize("code", [1011, 429, 503, "UNAVAILABLE", "RESOURCE_EXHAUSTED"])
def test_native_transient_errors_preserve_counts_and_hide_exception_details(code):
    from docksuno.voice import native_failure_message, NativeProviderFailure
    cause = NativeProviderFailure(code)
    cause.args = ("private provider credentials must never reach UI",)
    wrapped = RuntimeError("outer private details")
    wrapped.__cause__ = cause
    result = native_failure_message(wrapped)
    assert result["retryable"] is True
    assert result["code"] == "provider_temporarily_unavailable"
    assert "Saved counts are preserved" in result["message"]
    assert "private" not in str(result)


def test_native_auth_errors_are_not_marked_transient():
    from docksuno.voice import native_failure_message, NativeProviderFailure
    assert native_failure_message(NativeProviderFailure(401))["retryable"] is False


def test_native_websocket_disconnect_code_is_categorized():
    from websockets.exceptions import ConnectionClosedError
    from websockets.frames import Close
    from docksuno.voice import native_failure_message
    error = ConnectionClosedError(Close(1011, "Internal error"), None)
    assert native_failure_message(error)["retryable"] is True


def test_native_count_disagreement_requires_new_utterance_before_retry(receipt, monkeypatch):
    import asyncio
    from types import SimpleNamespace
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from docksuno.voice import router
    checks = []
    class Service:
        def get_receipt(self, _): return deepcopy(receipt)
    class Client:
        def __init__(self, **kwargs): self.aio = self
        async def aclose(self): pass
    class Runner:
        def __init__(self, **kwargs): self.agent = kwargs["agent"]
        async def close(self): pass
        async def run_live(self, **kwargs):
            base = dict(error_code=None, error_message=None, input_transcription=None, output_transcription=None, content=None, interrupted=False, turn_complete=False)
            tool = SimpleNamespace(name="propose_counts")
            args = {"expected_revision": 1, "line_id": "tea", "received": 95, "damaged": 5}
            yield SimpleNamespace(**{**base, "input_transcription": SimpleNamespace(text="టీ 8 వచ్చాయి, 5 డ్యామేజ్", finished=False)})
            checks.append(await self.agent.before_tool_callback(tool, args, None))
            # A model cannot choose a different number from the same ambiguous input.
            args["received"] = 8
            checks.append(await self.agent.before_tool_callback(tool, args, None))
            yield SimpleNamespace(**{**base, "input_transcription": SimpleNamespace(text="టీ 8 వచ్చాయి, 5 డ్యామేజ్", finished=True)})
            checks.append(await self.agent.before_tool_callback(tool, args, None))
            yield SimpleNamespace(**{**base, "output_transcription": SimpleNamespace(text="Please repeat the full product name and counts.", finished=True)})
            yield SimpleNamespace(**{**base, "input_transcription": SimpleNamespace(text="Tea 98 received five damaged", finished=True)})
            args["received"] = 98
            checks.append(await self.agent.before_tool_callback(tool, args, None))
            yield SimpleNamespace(**{**base, "turn_complete": True})
            await asyncio.Future()
    monkeypatch.setattr("docksuno.voice.get_service", lambda: Service())
    monkeypatch.setattr("docksuno.voice.voice_settings", lambda: {"configured": True, "provider": "developer", "model": "test-live"})
    monkeypatch.setattr("google.genai.Client", Client)
    monkeypatch.setattr("google.adk.runners.Runner", Runner)
    app = FastAPI(); app.include_router(router)
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live/test") as ws:
            ws.send_json({"type": "auth", "token": "operator-demo"})
            while ws.receive_json().get("type") != "turn_complete": pass
            ws.send_json({"type": "end"})
    assert [result["status"] if result else None for result in checks] == [422, 422, 422, None]
    assert receipt["lines"][0]["received"] is None


def test_stale_transcript_never_reaches_update(receipt, monkeypatch):
    class Service:
        def get_receipt(self, _): return receipt
        def update_lines(self, *args): raise AssertionError("must not mutate")
    monkeypatch.setattr("docksuno.voice.get_service", lambda: Service())
    with pytest.raises(HTTPException) as error:
        apply_transcript("test", TranscriptRequest(expected_revision=2, text="Tea 98 received 2 damaged"), {"id": "operator", "role": "operator"})
    assert error.value.status_code == 409


def test_websocket_unconfigured_does_not_connect_to_provider(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from docksuno.voice import router
    app = FastAPI(); app.include_router(router)
    monkeypatch.setattr("docksuno.voice.voice_settings", lambda: {"configured": False, "reason": "Credentials unavailable"})
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live/test") as ws:
            ws.send_json({"type": "auth", "token": "operator-demo"})
            assert ws.receive_json() == {"type": "error", "message": "Credentials unavailable"}


def test_websocket_supervisor_cannot_start_receiving_agent(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from starlette.websockets import WebSocketDisconnect
    from docksuno.voice import router
    app = FastAPI(); app.include_router(router)
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live/test") as ws:
            ws.send_json({"type": "auth", "token": "supervisor-demo"})
            with pytest.raises(WebSocketDisconnect) as error: ws.receive_json()
            assert error.value.code == 1008


@pytest.mark.parametrize("state,should_interrupt", [("readback_ready", True), ("committed", False), ("reversed", False)])
def test_mock_adk_stream_routes_audio_and_safe_interruption(receipt, monkeypatch, state, should_interrupt):
    """Mock ADK transport verifies wiring only; no native cloud audio was tested."""
    import asyncio
    from types import SimpleNamespace
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from docksuno.voice import router

    receipt["status"] = state
    receipt["readback"] = {"token": "r1", "text": "Review counts", "completed": True}
    calls = []
    class Service:
        reads = 0
        def get_receipt(self, _):
            self.reads += 1
            # Terminal-state tests model another action posting while voice is active.
            if self.reads == 1 and state in {"committed", "reversed"}:
                return {**receipt, "status": "draft", "readback": None}
            return receipt.copy()
        def interrupt(self, _, rev, actor):
            calls.append((rev, actor["role"]))
            return {**receipt, "revision": rev + 1, "status": "draft", "readback": None}
    class Client:
        def __init__(self, **kwargs):
            self.aio = self
            self.options = kwargs
        async def aclose(self): pass
    class Runner:
        def __init__(self, **kwargs):
            assert kwargs["agent"].name == "docksuno_receiving"
            assert len(kwargs["agent"].tools) == 4
            model = kwargs["agent"].model
            assert model.api_client is model._live_api_client
            assert model._live_api_client.options["project"] == "real-voice-project"
            assert model._live_api_client.options["http_options"].api_version == "v1beta1"
            assert "PO alias map" in kwargs["agent"].instruction
        async def close(self): pass
        async def run_live(self, **kwargs):
            vad = kwargs["run_config"].realtime_input_config.automatic_activity_detection
            assert vad.disabled is False and vad.prefix_padding_ms == 20 and vad.silence_duration_ms == 700
            base = dict(error_code=None, error_message=None, input_transcription=None, output_transcription=None, content=None, interrupted=False)
            yield SimpleNamespace(**{**base, "content": SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=b"\x00\x00"))])})
            yield SimpleNamespace(**{**base, "interrupted": True})
            await asyncio.Future()
    service = Service()
    monkeypatch.setattr("docksuno.voice.get_service", lambda: service)
    monkeypatch.setattr("docksuno.voice.voice_settings", lambda: {"configured": True, "provider": "vertex", "model": "test-live"})
    monkeypatch.setenv("GEMINI_CLOUD_PROJECT", "real-voice-project")
    monkeypatch.setattr("google.genai.Client", Client)
    monkeypatch.setattr("google.adk.runners.Runner", Runner)
    app = FastAPI(); app.include_router(router)
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live/test") as ws:
            ws.send_json({"type": "auth", "token": "operator-demo"})
            assert ws.receive_json()["message"] == "Gemini Live connecting"
            assert ws.receive_json()["message"] == "Gemini Live connected"
            metric = ws.receive_json()
            assert metric["name"] == "connection_to_first_audio_ms"
            assert metric["scope"] == "session_greeting" and metric["value"] >= 0
            assert ws.receive_json() == {"type": "audio", "data": "AAA=", "sample_rate": 24000}
            assert ws.receive_json()["type"] == "interrupted"
            if should_interrupt:
                assert ws.receive_json()["receipt"]["revision"] == 2
            ws.send_json({"type": "end"})
    assert bool(calls) == should_interrupt


def test_adk_stale_count_proposal_never_silently_retries(receipt):
    from docksuno.agents import create_receiving_agent
    calls = []
    class Service:
        def get_receipt(self, _): return receipt
        def update_lines(self, *args):
            calls.append(args)
            raise HTTPException(409, "Receipt changed")
    agent = create_receiving_agent("test", {"id": "operator", "role": "operator"}, Service())
    proposal = next(tool for tool in agent.tools if tool.__name__ == "propose_counts")
    result = proposal(1, "tea", 98, 2)
    assert result["status"] == 409
    assert "clarify" in result["action"]
    assert len(calls) == 1


def test_adk_multiline_counts_are_one_revision_bound_mutation(receipt):
    from docksuno.agents import create_receiving_agent, CountProposal
    from google.adk.tools import FunctionTool
    calls = []
    class Service:
        def update_lines(self, *args): calls.append(args); return {**receipt, "revision": 2}
    actor = {"id": "operator", "role": "operator"}
    agent = create_receiving_agent("test", actor, Service())
    proposal = next(tool for tool in agent.tools if tool.__name__ == "propose_receipt_counts")
    schema = FunctionTool(proposal)._get_declaration()
    assert schema.name == "propose_receipt_counts"
    assert "lines" in schema.parameters_json_schema["properties"]
    result = proposal(1, [CountProposal(line_id="tea", received=98, damaged=5), CountProposal(line_id="biscuits", received=40, damaged=0)])
    assert result["revision"] == 2
    assert calls == [("test", 1, [{"line_id": "tea", "received": 98, "damaged": 5}, {"line_id": "biscuits", "received": 40, "damaged": 0}], actor)]
    assert not {"approve", "commit", "confirm"} & {tool.__name__ for tool in agent.tools}


def test_readonly_supervisor_cloud_accessor_needs_no_http_tokens(monkeypatch):
    from docksuno.agents import SupervisorReceiptReader
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "synthetic-cloud-project")
    monkeypatch.delenv("FIRESTORE_EMULATOR_HOST", raising=False)
    monkeypatch.delenv("DOCKSUNO_OPERATOR_TOKEN", raising=False)
    monkeypatch.delenv("DOCKSUNO_SUPERVISOR_TOKEN", raising=False)
    project_seen = []
    monkeypatch.setattr("google.cloud.firestore.Client", lambda **kw: project_seen.append(kw["project"]) or object())
    reader = SupervisorReceiptReader()
    assert project_seen == ["synthetic-cloud-project"]
    assert not hasattr(reader, "commit") and not hasattr(reader, "update_lines")
    with pytest.raises(ValueError): reader.get_receipt("bad/path")


def test_voice_capacity_and_duplicate_session_rejected_without_provider(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from docksuno.voice import router, _ACTIVE_VOICE_RECEIPTS
    app = FastAPI(); app.include_router(router)
    monkeypatch.setattr("docksuno.voice.voice_settings", lambda: {"configured": True, "provider": "vertex", "model": "test"})
    _ACTIVE_VOICE_RECEIPTS.add("test")
    try:
        with TestClient(app) as client:
            with client.websocket_connect("/api/voice/live/test") as ws:
                ws.send_json({"type": "auth", "token": "operator-demo"})
                assert "already active" in ws.receive_json()["message"]
        assert "test" in _ACTIVE_VOICE_RECEIPTS
    finally:
        _ACTIVE_VOICE_RECEIPTS.discard("test")


def test_native_readback_transcript_requires_all_exact_counts(receipt):
    from docksuno.voice import readback_matches_receipt
    for line, received, damaged in zip(receipt["lines"], [98, 40], [2, 0]):
        line.update(received=received, damaged=damaged, saleable=received-damaged, missing=line["expected"]-received)
    canonical = "Assam Tea: 98 received, 2 damaged; 96 saleable, 2 quarantined and 2 missing. Butter Biscuits: 40 received, 0 damaged; 40 saleable, 0 quarantined and 0 missing. Check these counts then tap Confirm."
    assert readback_matches_receipt(canonical, receipt)
    assert readback_matches_receipt(canonical.replace("98", "ninety eight").replace("96", "ninety six").replace("40", "forty").replace("2", "two").replace("0", "zero"), receipt)
    assert not readback_matches_receipt(canonical.replace("2 damaged", "5 damaged", 1), receipt)
    assert not readback_matches_receipt("I cannot read that receipt. Please try again.", receipt)
    assert not readback_matches_receipt(canonical.split("Butter")[0], receipt)


def test_native_readback_needs_verified_audio_and_playback_ack(receipt, monkeypatch):
    import asyncio
    from types import SimpleNamespace
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from docksuno.voice import router
    for line, received, damaged in zip(receipt["lines"], [98, 40], [2, 0]):
        line.update(received=received, damaged=damaged, saleable=received-damaged, missing=line["expected"]-received)
    receipt["status"] = "draft"
    canonical = "Assam Tea: 98 received, 2 damaged; 96 saleable, 2 quarantined and 2 missing. Butter Biscuits: 40 received, 0 damaged; 40 saleable, 0 quarantined and 0 missing."
    completed = []
    class Service:
        def get_receipt(self, _): return receipt.copy()
        def prepare_readback(self, _, rev, actor):
            receipt.update(status="readback_ready", readback={"token": "native-token", "text": canonical, "completed": False})
            return deepcopy(receipt)
        def complete_readback(self, _, rev, token, actor):
            assert (rev, token) == (1, "native-token")
            completed.append(token)
            receipt["readback"]["completed"] = True
            return deepcopy(receipt)
    class Client:
        def __init__(self, **kwargs): self.aio = self
        async def aclose(self): pass
    class Runner:
        def __init__(self, **kwargs): pass
        async def close(self): pass
        async def run_live(self, **kwargs):
            queue = kwargs["live_request_queue"]
            base = dict(error_code=None, error_message=None, input_transcription=None, output_transcription=None, content=None, interrupted=False, turn_complete=False)
            await queue.get()  # Initial greeting request.
            yield SimpleNamespace(**base)  # Connected, but greeting still busy.
            await queue.get()  # Test supplies a harmless text event to release greeting.
            yield SimpleNamespace(**{**base, "turn_complete": True})
            await queue.get()  # Canonical readback request.
            half = len(canonical) // 2
            yield SimpleNamespace(**{**base, "output_transcription": SimpleNamespace(text=canonical[:half], finished=False), "content": SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=b"\x00\x00"))])})
            yield SimpleNamespace(**{**base, "output_transcription": SimpleNamespace(text=canonical[half:], finished=False)})
            yield SimpleNamespace(**{**base, "output_transcription": SimpleNamespace(text=canonical, finished=True)})
            yield SimpleNamespace(**{**base, "turn_complete": True})
            await asyncio.Future()
    service = Service()
    monkeypatch.setattr("docksuno.voice.get_service", lambda: service)
    monkeypatch.setattr("docksuno.voice.voice_settings", lambda: {"configured": True, "provider": "developer", "model": "test-live"})
    monkeypatch.setattr("google.genai.Client", Client)
    monkeypatch.setattr("google.adk.runners.Runner", Runner)
    app = FastAPI(); app.include_router(router)
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live/test") as ws:
            ws.send_json({"type": "auth", "token": "operator-demo"})
            assert ws.receive_json()["message"] == "Gemini Live connecting"
            assert ws.receive_json()["message"] == "Gemini Live connected"
            ws.send_json({"type": "readback", "expected_revision": 1})
            assert ws.receive_json()["code"] == "readback_busy"
            assert not completed and receipt["status"] == "draft"
            ws.send_json({"type": "text", "text": "Finish greeting"})
            assert ws.receive_json()["type"] == "turn_complete"
            ws.send_json({"type": "readback_played", "expected_revision": 1, "token": "native-token"})
            ws.send_json({"type": "readback", "expected_revision": 1})
            messages = []
            while not messages or messages[-1]["type"] != "readback_audio_end": messages.append(ws.receive_json())
            assert any(m["type"] == "audio" for m in messages)
            assert not completed
            assert ws.receive_json()["type"] == "turn_complete"
            ws.send_json({"type": "readback_played", "expected_revision": 1, "token": "native-token"})
            assert ws.receive_json()["receipt"]["readback"]["completed"] is True
            assert ws.receive_json()["type"] == "readback_complete"
            ws.send_json({"type": "end"})
    assert completed == ["native-token"]
