import re
import hashlib

def stable_id(text: str, length: int = 12) -> str:
    h = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return h[:length]

def clean_text(s: str) -> str:
    # light normalization only
    s = s.replace("\x00", " ")
    s = re.sub(r"\s+\n", "\n", s)
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()
