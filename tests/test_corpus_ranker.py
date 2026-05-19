from assd.intent.expand import expand_mock
from assd.corpus.loader import load_files
from assd.corpus.ranker import retrieve

def test_retrieve_prefers_dark_jungle_for_jungle_intent():
    intent=expand_mock("dark jungle amen submerged acid 162 bpm")
    ranked=retrieve(load_files(), intent, k=2)
    ids=[e.id for _,e in ranked]
    assert "canonical_dark_jungle_amen_001" in ids
    assert ids[0] != "rejected_edm_clean_001"
