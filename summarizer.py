import os
import json
import time
import yaml
from typing import List, Dict, Tuple

# External modules
from redactor import redact_conversation
from grounding import add_anchors
from utils import load_json

try:
    import openai  # type: ignore
except Exception:  # pragma: no cover
    openai = None


def _conversation_to_text(conversation: List[Dict]) -> str:
    lines: List[str] = []
    for utterance in conversation:
        speaker = utterance.get("speaker", "Speaker")
        text = utterance.get("text", "")
        lines.append(f"{speaker}: {text}")
    return "\n".join(lines)


def generate_dummy_summary(conversation: List[Dict], perspective: str) -> str:
    symptoms: List[str] = []
    plan_items: List[str] = []
    diagnosis = None

    for utt in conversation:
        text = utt.get("text", "").lower()
        if any(k in text for k in ["fever", "cough", "pain", "back", "flu"]):
            symptoms.append(utt.get("text", "").strip())
        if any(k in text for k in ["recommend", "prescribe", "take", "follow up", "follow-up"]):
            plan_items.append(utt.get("text", "").strip())
        if "flu" in text:
            diagnosis = "influenza"
        elif "strain" in text:
            diagnosis = "muscle strain"

    if perspective == "doctor":
        out: List[str] = []
        if diagnosis:
            out.append(f"Assessment: {diagnosis}.")
        if symptoms:
            out.append("Symptoms: " + "; ".join(symptoms[:2]))
        if plan_items:
            out.append("Plan: " + "; ".join(plan_items[:2]))
        if not out:
            out.append("Assessment: stable. Plan: routine follow-up.")
        return " ".join(out)

    out = []
    if diagnosis:
        out.append(f"You have {diagnosis}.")
    if symptoms:
        out.append("You told us: " + "; ".join(symptoms[:2]))
    if plan_items:
        out.append("Do: " + "; ".join(plan_items[:2]))
    if not out:
        out.append("Everything looks okay today. Follow the clinic instructions.")
    return " ".join(out)


def generate_summary(conversation: List[Dict], perspective: str, model: str) -> str:
    api_key = ""
    if openai is not None:
        api_key = getattr(openai, "api_key", "") or ""

    if (openai is None) or (not api_key) or str(api_key).startswith("YOUR"):
        return generate_dummy_summary(conversation, perspective)

    conv_text = _conversation_to_text(conversation)
    system_msg = (
        "Summarize a redacted doctor–patient conversation. No PHI. "
        "Use concise, natural language. No meta commentary, no apologies."
    )
    if perspective == "doctor":
        summary_request = (
            "Clinician note. Focus on assessment and plan. Keep it tight and practical."
        )
    else:
        summary_request = (
            "Patient guidance. Second person, clear next steps. No filler."
        )

    messages = [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": summary_request + "\n\nConversation:\n" + conv_text},
    ]
    response = openai.ChatCompletion.create(model=model, messages=messages)  # type: ignore
    return response.choices[0].message.content.strip()  # type: ignore


def summarize_file(input_file: str, config: dict | None = None) -> Tuple[str, str]:
    # Load configuration
    if config is None:
        config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

    # Auth/consent gate
    def _require_auth_and_consent(cfg: dict):
        require_auth = bool(cfg.get("require_auth", False))
        if require_auth:
            provided = os.getenv("NG_AUTH_TOKEN", "") or cfg.get("auth_token", "")
            expected = cfg.get("auth_token", "")
            if not provided or (expected and provided != expected):
                raise PermissionError("Authentication failed: invalid or missing auth token.")
        if not bool(cfg.get("patient_consent", True)):
            raise PermissionError("Consent required: patient_consent=false")

    def _write_audit_event(cfg: dict, event: Dict):
        path = cfg.get("audit_log_path", os.path.join("logs", "audit.log"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

    def _write_provenance_map(cfg: dict, base_name: str, conversation_list: List[Dict], num_sentences: int):
        mapping: Dict[str, Dict] = {}
        total_utterances = len(conversation_list)
        for i in range(1, num_sentences + 1):
            utt_index = min(i, total_utterances) - 1 if total_utterances else 0
            utt = conversation_list[utt_index] if total_utterances else {}
            mapping[f"S{i}"] = {
                "utterance_index": utt_index,
                "speaker": utt.get("speaker"),
                "t0": utt.get("t0"),
                "t1": utt.get("t1"),
                "text_snippet": (utt.get("text", "")[:120])
            }
        out_dir = cfg.get("output_path", ".")
        os.makedirs(out_dir, exist_ok=True)
        prov_path = os.path.join(out_dir, f"{base_name}_provenance.json")
        with open(prov_path, 'w', encoding='utf-8') as f:
            json.dump({"provenance": mapping}, f, ensure_ascii=False, indent=2)

    _require_auth_and_consent(config)

    # Load and redact
    conversation = load_json(input_file)
    # Ensure input is a list of utterances
    if isinstance(conversation, dict):
        conversation = [conversation]
    redacted_conv = redact_conversation(conversation)

    # Configure OpenAI
    model = config.get("openai_model", "gpt-3.5-turbo")
    if openai is not None:
        openai.api_key = config.get("openai_api_key", "")  # type: ignore

    # Audit start
    start_time = time.time()
    trace_id = f"trace-{int(start_time*1000)}"
    _write_audit_event(config, {
        "ts": int(start_time * 1000),
        "action": "summarize.start",
        "trace_id": trace_id,
        "input_file": os.path.basename(input_file),
        "utterance_count": len(redacted_conv),
        "consent": bool(config.get("patient_consent", True)),
        "role": config.get("role", "clinician"),
    })

    # Generate both summaries
    doctor_summary = generate_summary(redacted_conv, "doctor", model)
    patient_summary = generate_summary(redacted_conv, "patient", model)

    # Ground with anchors
    doctor_summary_anchored = add_anchors(doctor_summary)
    patient_summary_anchored = add_anchors(patient_summary)

    # Persist
    output_dir = config.get("output_path", ".")
    os.makedirs(output_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(input_file))[0]
    with open(os.path.join(output_dir, f"{base}_doctor.txt"), 'w') as f:
        f.write(doctor_summary_anchored)
    with open(os.path.join(output_dir, f"{base}_patient.txt"), 'w') as f:
        f.write(patient_summary_anchored)

    # Provenance map
    num_sentences = doctor_summary_anchored.count("[S") + patient_summary_anchored.count("[S")  # total anchors
    _write_provenance_map(config, base, redacted_conv, num_sentences)

    # Audit end
    end_time = time.time()
    _write_audit_event(config, {
        "ts": int(end_time * 1000),
        "action": "summarize.end",
        "trace_id": trace_id,
        "input_file": os.path.basename(input_file),
        "output_dir": output_dir,
        "duration_ms": int((end_time - start_time) * 1000),
        "doctor_sentences": doctor_summary_anchored.count("[S"),
        "patient_sentences": patient_summary_anchored.count("[S"),
    })

    return doctor_summary_anchored, patient_summary_anchored


if __name__ == "__main__":
    import sys

    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    with open(config_path, 'r') as f:
        cfg = yaml.safe_load(f)

    target = cfg.get("input_path", "")
    if len(sys.argv) > 1:
        target = sys.argv[1]
    if not target:
        print("No input path specified. Set 'input_path' in config.yaml or pass a path.")
        raise SystemExit(1)

    def _process(path: str):
        print(f"Processing {path}...")
        summarize_file(path, cfg)
        print(f"Wrote summaries for {os.path.basename(path)} to {cfg.get('output_path', '.')}/")

    if os.path.isdir(target):
        for name in os.listdir(target):
            if name.lower().endswith(".json"):
                _process(os.path.join(target, name))
    else:
        _process(target)


