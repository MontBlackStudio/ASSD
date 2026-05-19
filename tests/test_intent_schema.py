import pytest
from pydantic import ValidationError
from assd.intent.expand import expand_mock
from assd.intent.schema import Intent

def test_expand_mock_returns_valid_sector212_intent():
    intent=expand_mock("Sector 212 dark jungle acid 162 bpm no festival energy")
    assert isinstance(intent, Intent)
    assert intent.bpm == 162
    assert "dark_jungle" in intent.family
    assert "acid_techno" in intent.family
    assert intent.drums.break_density > 0.8

def test_intent_rejects_out_of_range_density():
    data=expand_mock("acid 140 bpm").model_dump()
    data['drums']['break_density']=2
    with pytest.raises(ValidationError):
        Intent.model_validate(data)
