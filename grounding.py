import re

def add_anchors(summary_text: str) -> str:
    sentences = re.split(r'(?<=[.!?])\s+', summary_text.strip())
    out = []
    n = 1
    for sentence in sentences:
        if not sentence:
            continue
        s = sentence.strip()
        if not s:
            continue
        s = f"{s} [S{n}]"
        out.append(s)
        n += 1
    return "\n".join(out)
