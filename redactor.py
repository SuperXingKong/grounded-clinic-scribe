import re

NAME_PATTERN = re.compile(r'\b(?!(?:Name|Phone|Address|Birthdate)\b)(?:Dr\.?\s*)?[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b')
PHONE_PATTERN = re.compile(r'\(?\d{3}\)?[-\s]?\d{3}[-\s]?\d{4}\b')
DATE_PATTERN = re.compile(r'\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}/\d{1,2}/\d{4}\b')
ADDRESS_PATTERN = re.compile(r'\b\d+\s+[A-Za-z0-9\s]+(?:Street|St|Road|Rd|Avenue|Ave|Boulevard|Blvd|Lane|Ln|Drive|Dr|Way|Court|Ct)(?:,\s*[A-Za-z\s]+)?\b')
MRN_PATTERN = re.compile(r'\bMRN\s*\d+\b')

def redact_text(text: str) -> str:
    text = PHONE_PATTERN.sub('[PHONE]', text)
    text = DATE_PATTERN.sub('[DATE]', text)
    text = ADDRESS_PATTERN.sub('[ADDRESS]', text)
    text = MRN_PATTERN.sub('[MRN]', text)
    text = NAME_PATTERN.sub('[NAME]', text)
    return text

def redact_conversation(conversation: list) -> list:
    redacted_conv = []
    for utt in conversation:
        clean_text = redact_text(utt.get("text", ""))
        new_utt = utt.copy()
        new_utt["text"] = clean_text
        redacted_conv.append(new_utt)
    return redacted_conv
