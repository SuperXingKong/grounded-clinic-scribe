from summarizer import summarize_file

def test_summary():
    """Generate a side-by-side comparison of doctor vs patient summaries."""
    doc_summary, patient_summary = summarize_file("data/consult_1.json")
    lines_doc = doc_summary.split("\n")
    lines_pat = patient_summary.split("\n")
    max_len = max(len(lines_doc), len(lines_pat))
    with open("brief.md", "w") as f:
        f.write("| Doctor's Summary | Patient's Summary |\n")
        f.write("| --- | --- |\n")
        for i in range(max_len):
            doc_line = lines_doc[i] if i < len(lines_doc) else ""
            pat_line = lines_pat[i] if i < len(lines_pat) else ""
            doc_cell = doc_line.replace('|', '\\|')
            pat_cell = pat_line.replace('|', '\\|')
            f.write(f"| {doc_cell} | {pat_cell} |\n")
        f.write("\n")
        f.write("**Differences:** The doctor's summary is more technical and written in third person, while the patient's summary is simpler and addresses the patient directly.\n")
    print("Comparison brief written to brief.md.")
