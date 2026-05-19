from assd.intent.expand import expand_mock
from assd.render.events import build_superdirt_events, event_to_osc_args


def test_dark_jungle_intent_builds_timed_superdirt_events_without_pads():
    intent = expand_mock(
        "Sector 212 pirate transmission, 162 bpm, dark jungle drums, submerged acid bass, no pads, no festival energy"
    )

    events = build_superdirt_events(intent, candidate_code="candidate one", variant_index=1)

    assert events
    assert events == sorted(events, key=lambda event: event.time_seconds)
    assert min(event.time_seconds for event in events) >= 0
    assert max(event.time_seconds for event in events) < 16
    samples = {event.sample for event in events}
    assert "bd" in samples
    assert samples & {"amen", "breaks125", "jvbass"}
    assert samples & {"sawtooth", "superhammond"}
    assert "pad" not in samples


def test_event_to_osc_args_emits_superdirt_key_value_pairs():
    event = build_superdirt_events(expand_mock("dark jungle acid 162 bpm"), "candidate one", 1)[0]

    args = event_to_osc_args(event, port_cps=0.675)

    assert args[0:4] == ["orbit", event.orbit, "s", event.sample]
    assert "gain" in args
    assert "speed" in args
    assert "cps" in args
    assert "cycle" in args
    assert "delta" in args
    assert all(not isinstance(arg, bool) for arg in args)
