from assd.intent.expand import expand_mock
from assd.generation.strudel_generator import generate_candidate, validate_code

def test_generate_candidate_is_valid_and_deterministic():
    intent=expand_mock("Sector 212 dark jungle acid 162 bpm")
    a=generate_candidate(intent, [], 1)
    b=generate_candidate(intent, [], 1)
    assert a == b
    assert validate_code(a) == []
    assert "```" not in a
