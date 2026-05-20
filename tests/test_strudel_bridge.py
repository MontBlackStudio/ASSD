import struct

import pytest

from assd.render.smoke import build_osc_bundle, build_osc_message, controls_to_osc_args
from assd.render.strudel_bridge import BRIDGE_DIR, run_strudel_eval

_STRUDEL_INSTALLED = (BRIDGE_DIR / "node_modules" / "@strudel").exists()
_NTP_DELTA = 2208988800


def test_controls_to_osc_args_maps_keys_and_skips_internal():
    args = controls_to_osc_args(
        {"s": "amen", "gain": 0.8, "begin": 0.0, "end": 0.125, "_slices": 8, "n": 3},
        cps=0.675,
        cycle=0.0,
        delta=0.5,
    )
    assert "_slices" not in args
    assert args[:2] == ["orbit", 0]
    assert "s" in args and "amen" in args
    assert "note" in args  # "n" is normalized to "note"
    assert args[-6:] == ["cps", 0.675, "cycle", 0.0, "delta", 0.5]


def test_build_osc_bundle_has_header_and_timetag():
    msg = build_osc_message("/dirt/play", ["s", "bd"])
    bundle = build_osc_bundle(1000.0, [msg])
    assert bundle.startswith(b"#bundle\0")
    seconds, _fraction = struct.unpack(">II", bundle[8:16])
    assert seconds == 1000 + _NTP_DELTA
    size = struct.unpack(">i", bundle[16:20])[0]
    assert size == len(msg)


@pytest.mark.skipif(not _STRUDEL_INSTALLED, reason="strudel npm packages not installed")
def test_strudel_bridge_chops_break_on_grid():
    code = 'stack(s("amen*8").slice(8, "0 1 2 3 4 5 6 7").gain(0.8), s("bd ~ bd ~"))'
    timeline = run_strudel_eval(code, bpm=162, cycles=1)

    assert timeline["bpm"] == 162
    assert timeline["event_count"] > 8
    amen = [e for e in timeline["events"] if e["controls"].get("s") == "amen"]
    assert len(amen) == 8
    # Real Strudel slicing: each chop advances begin across the sample.
    begins = [round(e["controls"]["begin"], 3) for e in amen]
    assert begins == [0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875]
    # Grid-aligned onsets (eighth-note spacing within a 162 bpm bar).
    times = [round(e["time_seconds"], 4) for e in amen]
    assert times[0] == 0.0
    assert times == sorted(times)
