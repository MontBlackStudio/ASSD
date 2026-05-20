import pytest

from assd.corpus.loader import CorpusEntry, load_files
from assd.corpus.ranker import retrieve
from assd.generation.strudel_generator import generate_candidate, validate_code
from assd.intent.expand import expand_mock
from assd.render.strudel_bridge import BRIDGE_DIR, run_strudel_eval

_STRUDEL_INSTALLED = (BRIDGE_DIR / "node_modules" / "@strudel").exists()


def test_generate_candidate_is_valid_and_deterministic():
    intent = expand_mock("Sector 212 dark jungle acid 162 bpm")
    a = generate_candidate(intent, [], 1)
    b = generate_candidate(intent, [], 1)
    assert a == b
    assert validate_code(a) == []
    assert "```" not in a


def test_generate_candidate_chops_break_with_slice():
    intent = expand_mock("Sector 212 dark jungle acid 162 bpm")
    code = generate_candidate(intent, [], 1)
    assert ".slice(" in code
    assert ".swingBy(" in code
    assert ".orbit(1)" in code  # bass on its own orbit


def test_no_pads_intent_omits_pad_layer():
    intent = expand_mock("dark jungle 162 bpm no pads")
    code = generate_candidate(intent, [], 1)
    assert ".orbit(3)" not in code


def test_corpus_examples_steer_break_sample():
    intent = expand_mock("dark jungle amen 162 bpm")
    example = CorpusEntry(
        id="x",
        tier="canonical",
        family=["dark_jungle"],
        bpm_range=(150, 170),
        tags=["think"],
        anti_tags=[],
        intent_features={"drums.break_density": 0.9},
        strudel_code='s("think*8")',
        notes="",
    )
    code = generate_candidate(intent, [example], 1)
    assert 's("think")' in code


@pytest.mark.skipif(not _STRUDEL_INSTALLED, reason="strudel npm packages not installed")
def test_generated_candidates_evaluate_in_strudel_bridge():
    intent = expand_mock("Sector 212 dark jungle, chopped amen, submerged acid, 162 bpm, no pads")
    examples = [e for _s, e in retrieve(load_files(), intent, k=8) if e.tier not in {"rejected", "anti-pattern"}][:5]
    for idx in (1, 2, 3):
        code = generate_candidate(intent, examples, idx)
        timeline = run_strudel_eval(code, bpm=intent.bpm, cycles=2)
        assert timeline["event_count"] > 0
        amen = [e for e in timeline["events"] if e["controls"].get("s") == "amen"]
        # The break must be sliced, not retriggered whole: distinct begin offsets.
        begins = {round(e["controls"].get("begin", 0), 3) for e in amen}
        assert len(begins) > 4
