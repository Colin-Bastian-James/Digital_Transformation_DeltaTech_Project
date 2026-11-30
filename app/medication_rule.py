"""Medication-advice rule, checked AFTER the red flags and BEFORE the model.

A triage tool directs patients; it must not advise on medicines or doses
(M3 feedback). Patterns live in prompts/medication_questions.json: to add one,
edit that file, no code change needed.

check_medication_question(text) returns {"reason": ..., "matched": ...}
or None if the message is not a question asking for medication advice.
"""
import json
import re
from pathlib import Path

from red_flags import is_negated, normalise

ROOT = Path(__file__).resolve().parent.parent
MEDICATION_FILE = ROOT / "prompts" / "medication_questions.json"

_DATA = json.loads(MEDICATION_FILE.read_text(encoding="utf-8"))
REASON = _DATA["reason"]
PATTERNS = [re.compile(p.replace("MED", _DATA["med_words"])) for p in _DATA["patterns"]]


def check_medication_question(symptoms: str):
    text = normalise(symptoms)
    for pattern in PATTERNS:
        for match in pattern.finditer(text):
            if not is_negated(text, match.start()):
                return {"reason": REASON, "matched": match.group(0)}
    return None
