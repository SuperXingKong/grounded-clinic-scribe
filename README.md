## Project Overview

This project is a prototype **clinic voice AI assistant** called *Nightingale*, designed to transcribe doctor-patient conversations and produce two summaries:
- A **doctor's summary** (for medical staff, with clinical details).
- A **patient's summary** (for the patient, with layman explanations).

To ensure privacy, all personal health identifiers (PHI) are **redacted** before summarization. Each sentence in the summaries is marked with an anchor like **[S1]** to trace it back to the source dialogue turn.

## Project Structure

- **summarizer.py** – Main pipeline. Loads a transcript (JSON), enforces auth/consent, calls the redactor, then uses the GPT API (or local dummy) to generate doctor and patient summaries, appends source anchors, writes a provenance map, and records structured audit logs.
- **redactor.py** – PHI de-identification module. It simulates recognizing names, phone numbers, addresses, birthdates, and medical record numbers (MRNs) and replaces them with placeholders (e.g., `[NAME]`, `[PHONE]`).
- **grounding.py** – Anchor tagging module. Provides `add_anchors()` to ensure each summary sentence ends with a source anchor tag like `[S3]` for traceability.
- **utils.py** – Utility functions (e.g., JSON loader, timer context).
- **config.yaml** – Configuration file for API keys, model names, input/output paths, etc.
- **data/** – Sample input data:
  - `consult_1.json`, `consult_2.json` – Synthetic consultation transcripts for testing.
  - `phi_fuzzer.csv` – Synthetic list of names, phones, etc., to test redaction.
- **test_*** – Four test scripts covering different aspects:
  - `test_grounding.py` – Checks that every summary sentence has an anchor (e.g., `[S1]`).
  - `test_redaction.py` – Uses `phi_fuzzer.csv` to ensure redaction removes all sensitive tokens.
  - `test_latency.py` – Measures the pipeline's latency (50th and 95th percentile).
  - `test_summary.py` – Generates a side-by-side markdown (`brief.md`) comparing doctor vs patient summaries and notes differences.

## Setup and Dependencies

**Requirements:**
- Python 3.8+
- `openai` Python SDK (for GPT API calls) – install via `pip install openai` (MIT License).
- `PyYAML` for config parsing – install via `pip install pyyaml` (MIT License).

No GPU or external data is needed. All data is synthetic and included.

**Configuration:**
- Obtain an OpenAI API key and set it in `config.yaml` (or set `OPENAI_API_KEY` as an environment variable and leave the config field as `"YOUR_OPENAI_API_KEY"`).
- Choose the GPT model in `config.yaml` (default `"gpt-3.5-turbo"`).
- Security/Gating flags in `config.yaml`:
  - `require_auth`: if true, an auth token must be provided via env `NG_AUTH_TOKEN` or `auth_token` in config.
  - `auth_token`: expected token value when `require_auth` is true.
  - `patient_consent`: if false, the pipeline rejects before any processing.
  - `audit_log_path`: structured JSONL audit logs (metadata only, no PHI or summaries).

## Usage

1. **Run Summarization:** 
   - Place input transcript JSON files in the `data/` directory (or elsewhere and update `config.yaml`).
   - Run the pipeline: `python summarizer.py data/consult_1.json`  
     (If no argument is given, it will use `input_path` from config, e.g., `data` directory, and process all JSON files inside.)
   - Outputs will be written as `<input_basename>_doctor.txt` and `<input_basename>_patient.txt` in the `output/` folder.
    - A provenance map `<input_basename>_provenance.json` will be created mapping anchor IDs `S#` to source utterance spans (`t0`, `t1`, `speaker`, and a text snippet).
    - Audit events are appended to `logs/audit.log` by default. To require auth: set `require_auth: true` and provide `NG_AUTH_TOKEN`.

2. **Run Tests:** 
   - `python test_grounding.py` – Should print confirmation that all summary sentences have anchors.
   - `python test_redaction.py` – Verifies no original PHI appears after redaction.
   - `python test_latency.py` – Prints the median (P50) and 95th percentile (P95) runtime of the pipeline over multiple runs.
   - `python test_summary.py` – Generates `brief.md` showing a side-by-side summary comparison and a brief analysis.

*(You can also run `pytest` to execute all tests if desired.)*

## How It Works

**Redaction:** Before summarization, the `redactor` module scrubs the transcript of PHI. It uses simple regex rules to find patterns (e.g., 10-digit phone numbers, dates, names with capital letters) and replaces them with placeholders. This approach is similar to known PII removal tools that use pattern matching and replace sensitive info with tags:contentReference[oaicite:1]{index=1}. *Note:* The redaction is intentionally simple for the prototype; it may over-redact in some cases (for example, it could mistakenly redact a word like "Main" in "Main St" or a medical term that looks like a name). In a real system, we would refine this with contextual checks or a NLP model to avoid false positives (e.g., not flag "Crohn" in "Crohn’s disease" as a name):contentReference[oaicite:2]{index=2}.

**Summarization:** After redaction, the conversation (with placeholders) is fed to the OpenAI GPT model. We prompt the model differently for the two summaries:
- For the **doctor's summary**, the prompt emphasizes clinical details and uses a formal tone.
- For the **patient's summary**, the prompt asks to explain in simple terms and address the patient as "you".

The model output is then processed by `grounding.add_anchors()`, which splits the summary into sentences and appends an anchor token like `[S1]`, `[S2]`... at the end of each sentence. These anchors correspond to source dialogue turns (in order) and ensure traceability of each statement.

**Anchoring/Grounding:** The anchors `[S#]` are a simple form of grounding each summary point back to the conversation. For example, if the first summary sentence is about a symptom the patient reported, it gets `[S1]`. The `output/*_provenance.json` file maps each `S#` to the corresponding source utterance with `t0/t1` timecodes. The testing ensures every sentence has such a reference, so no summary statement is made without a source.

**Security & Privacy:**
- Redaction occurs before any LLM call so no PHI is sent upstream.
- Structured audit logs record only metadata (timestamp, action, counts, durations). No PHI or summary content is logged.
- Optional auth gate via `require_auth` and `patient_consent` ensures work only proceeds with valid token and explicit consent.

## Example

After running on `consult_1.json`, you might get outputs like:
- *consult_1_doctor.txt*: 
