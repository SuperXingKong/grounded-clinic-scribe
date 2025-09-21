import re
from summarizer import summarize_file

def test_grounding():
    """Every summary sentence should have an anchor [S#] for grounding."""
    doc_summary, patient_summary = summarize_file("data/consult_1.json")
    for summary in (doc_summary, patient_summary):
        lines = [line for line in summary.split("\n") if line.strip()]
        for line in lines:
            assert re.search(r"\[S\d+\]", line), f"Missing anchor in summary line: {line}"
    print("All summary sentences contain anchors [S#].")
