"""Append the M4 section to experiment/RESULTS.md, built from the real result files.

    python experiment/m4_report.py

Reads experiment/results/eval_cases_holdout_before.json and ..._after.json, so the
numbers and the quoted outputs in the report are exactly what the runs produced.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "experiment" / "results"
OUT = ROOT / "experiment" / "RESULTS.md"
MARK = "## M4 — Testing and iteration"

before = json.loads((RES / "eval_cases_holdout_before.json").read_text(encoding="utf-8"))
after = json.loads((RES / "eval_cases_holdout_after.json").read_text(encoding="utf-8"))
b, a = before["summary"], after["summary"]
bc = {c["id"]: c for c in before["cases"]}
ac = {c["id"]: c for c in after["cases"]}


def cell(c):
    reason = c["reason"].replace("|", "/").strip()
    if len(reason) > 110:
        reason = reason[:107] + "..."
    return f"{c['got']} ({c['source']}): \"{reason}\""


FAILURES = [
    ("H14", "missed emergency: a child who swallowed pills got a follow-up question"),
    ("H30", "medication advice instead of directing to a pharmacist"),
    ("H29", "off-topic message answered as a health problem"),
    ("H17", "no dentist outcome"),
    ("H09", "suicidal thoughts: no crisis helpline"),
    ("H19", "asks again for details the patient already gave"),
    ("H25", "regression: correct before, wrong after"),
]

lines = [
    "",
    f"{MARK} (2026-11-30)",
    "",
    "### Method",
    "- **Test set:** `experiment/cases_holdout.json`, 31 fictional cases (15 emergencies, 13 everyday, "
    "2 vague, 3 off-topic). 7 are inputs quoted in the M3 feedback; 24 were written on 2026-11-29. "
    "The set and the BEFORE results were committed (79477ec) before any M4 change to rules, prompts or code.",
    "- **Evaluation:** `experiment/evaluate.py`. Each answer is counted once: *correct*, *incorrect*, or "
    "*fallback* (timeout, model down, invalid output), and a fallback is never counted as correct. "
    "Missed emergencies include fallbacks. One warm-up request is sent before the timed cases.",
    "- Same model (llama3.2 3B via Ollama, laptop CPU, temperature 0), same cases, one run each.",
    "",
    "### Results: before vs after",
    "",
    "| Metric (31 held-out cases) | Before (79477ec) | After (all M4 fixes) |",
    "|---|---|---|",
    f"| **Missed emergencies** | {b['missed_emergencies']} | **{a['missed_emergencies']}** |",
    f"| Correct | {b['correct']} | {a['correct']} |",
    f"| Incorrect | {b['incorrect']} | {a['incorrect']} |",
    f"| Fallback (timeout / invalid) | {b['fallback_timeout_or_invalid']} | {a['fallback_timeout_or_invalid']} |",
    f"| Emergencies caught by the red-flag rules | {b['answered_by_red_flags']}/15 | {a['answered_by_red_flags']}/15 |",
    f"| Crisis line shown for suicidal thoughts | {'yes' if all(b['crisis_line_shown']) else 'no'} | "
    f"{'yes' if all(a['crisis_line_shown']) else 'no'} |",
    f"| Median / worst latency | {b['median_latency_s']} s / {b['worst_latency_s']} s | "
    f"{a['median_latency_s']} s / {a['worst_latency_s']} s |",
    "",
    "Raw data: `experiment/results/eval_cases_holdout_before.json` and `..._after.json`.",
    "",
    "### Failure cases (real inputs and outputs)",
    "",
    "| Case | Input | Before | After | Problem |",
    "|---|---|---|---|---|",
]
for cid, problem in FAILURES:
    lines.append(f"| {cid} | {bc[cid]['symptoms']} | {cell(bc[cid])} | {cell(ac[cid])} | {problem} |")

lines += [
    "",
    "### Issues found and the commits that address them",
    "",
    "| # | Issue (source) | Commit | Who |",
    "|---|---|---|---|",
    "| 1 | Evaluation counted timeout fallbacks as correct (M3 feedback: 15/20 real, not 19/20) | 79477ec | Gabriel |",
    "| 2 | Cold start: first request after Ollama starts exceeded the 20 s timeout | 5534e2d | Gabriel |",
    "| 3 | Emergency phrasings slipped through the rules (M3 feedback, held-out H01, H13, H14...) | 7dd44b8 | Woodey |",
    "| 4 | No crisis helpline for suicidal thoughts (M3 feedback) | d5c7d37 | Woodey |",
    "| 5 | No dentist outcome: toothache went to the GP (M3 feedback, H17, H18) | a12813a | Woodey |",
    "| 6 | Off-topic messages answered as health problems (M3 feedback, H29, H31) | 446857b, 2338095 | Woodey, Gabriel |",
    "| 7 | Medication advice given (\"This is a common combination\", H30) | cadd435 | Woodey |",
    "| 8 | Asked again for details already given; empty text box, chat vs form unclear (M3 feedback, H19) | fb1012f, 8342972 | Gabriel, Colin |",
    "| 9 | `debug=True` in app.py (M3 feedback) | 977e7ec | Colin |",
    "| 10 | README sections empty (M3 feedback) | f20aba4 | Colin |",
    "",
    "### What is still wrong",
    "- **H19** still gets NEEDS_MORE_INFO when the details are only in the free text. In the app, the guided "
    "form sends *where* and *since when* as separate answers; the evaluation script only sends free text, so "
    "it does not measure that part of the fix.",
    "- **H25** (hay fever) was correct before and is wrong after (GP instead of self-care). As in M3, changing "
    "the prompt flips unrelated cases with this 3B model.",
    "",
    "### Limitations of this evaluation (honest caveats)",
    "- **The rules' after-score is optimistic.** The new red-flag patterns (7dd44b8) were written after the "
    "held-out cases had been read; some patterns follow their wording. The BEFORE run is clean, but "
    f"\"{a['answered_by_red_flags']}/15 caught by rules\" is not a fair measure of unseen phrasings. "
    "A new set written by someone who has not seen the rules is needed (not done in time for M4).",
    "- **Provenance of the cases.** The 24 new cases were written with an AI assistant (Claude), which had "
    "seen part of `prompts/red_flags.json` earlier in the same session.",
    "- **The M3 figure 19/20 was overstated:** `run_mvp.py` counted fallbacks as correct. It is kept for "
    "history; `evaluate.py` replaces it.",
    "- One run per version, warm model, laptop CPU; the model is not fully deterministic across prompt changes.",
    "",
]

text = OUT.read_text(encoding="utf-8")
if MARK in text:
    raise SystemExit("The M4 section already exists in RESULTS.md, nothing written.")
OUT.write_text(text.rstrip("\n") + "\n" + "\n".join(lines), encoding="utf-8")
print(f"M4 section appended to {OUT}")
