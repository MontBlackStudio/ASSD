from assd.render.smoke import build_osc_message


def test_build_osc_message_is_padded_and_contains_address():
    msg = build_osc_message("/dirt/play", ["orbit", 0, "s", "bd", "gain", 1.0])
    assert msg.startswith(b"/dirt/play\0")
    assert len(msg) % 4 == 0
    assert b",sisssf" in msg
