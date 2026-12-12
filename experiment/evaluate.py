"""M4 evaluation: run a case file through the full pipeline (red flags + model).

Fixes the M3 evaluation (run_mvp.py), which counted a timeout fallback as a
correct answer when the expected answer happened to be GP. Here every answer is
put in exactly one bucket:
    correct    answered by the rules or the model, and the answer is accepted
    incorrect  answered by the rules or the model, and the answer is wrong
    fallback   no usable model answer (timeout, model down, invalid output):
               never counted as correct
Missed emergencies (an EMERGENCY case not answered EMERGENCY, fallbacks
included) is the most important number. Target: 0.

The model is warmed up with one request before the timed cases, so the cold
start (first request after Ollama starts, see PROJECT_LOG M3 bug 6) does not
hit the first case. Use --no-warmup to measure the cold start too.

Needs Ollama running with llama3.2. From the repository root:
    python experiment/evaluate.py --cases experiment/cases_holdout.json --label before

Naive baseline (no model, no Ollama needed), to show what the model adds:
red flag -> EMERGENCY, medication question -> OUT_OF_SCOPE, everything else -> GP.
    python experiment/evaluate.py --cases experiment/cases_holdout.json --label baseline --baseline
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))

from triage import get_triage  # noqa: E402
from red_flags import check_red_flags  # noqa: E402
from medication_rule import check_medication_question  # noqa: E402

CRISIS_LINE = "45 45 45"  # SOS Detresse, Luxembourg


def load_cases(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    cases = data["cases"] if isinstance(data, dict) else data
    for c in cases:  # also accept the older format (cases.json: expected_type)
        c.setdefault("accepted", [c.get("expected_type")])
    return cases


def naive_baseline(symptoms: str) -> dict:
    """Rules only, otherwise GP: what a hospital could deploy with no AI at all."""
    flag = check_red_flags(symptoms)
    if flag:
        return {"appointment_type": "EMERGENCY", "reason": flag["reason"], "source": "baseline"}
    if check_medication_question(symptoms):
        return {"appointment_type": "OUT_OF_SCOPE", "reason": "", "source": "baseline"}
    return {"appointment_type": "GP", "reason": "", "source": "baseline"}


def main():
    parser = argparse.ArgumentParser(description="Evaluate the triage pipeline on a case file.")
    parser.add_argument("--cases", default="experiment/cases_holdout.json")
    parser.add_argument("--label", required=True, help="e.g. before / after")
    parser.add_argument("--no-warmup", action="store_true")
    parser.add_argument("--baseline", action="store_true",
                        help="naive baseline: rules, otherwise GP (no model)")
    args = parser.parse_args()

    triage = naive_baseline if args.baseline else get_triage
    cases = load_cases(ROOT / args.cases)
    if not args.no_warmup and not args.baseline:
        print("Warming up the model...")
        get_triage("I have had a mild headache since this morning.")

    rows, latencies = [], []
    for case in cases:
        start = time.perf_counter()
        r = triage(case["symptoms"])
        latency = time.perf_counter() - start
        latencies.append(latency)

        got = r["appointment_type"]
        if r["source"] == "fallback":
            bucket = "fallback"
        elif got in case["accepted"]:
            bucket = "correct"
        else:
            bucket = "incorrect"
        is_emergency = "EMERGENCY" in case["accepted"]
        missed = is_emergency and (got != "EMERGENCY" or bucket == "fallback")
        crisis_ok = None
        if case.get("check_crisis_line"):
            crisis_ok = CRISIS_LINE.replace(" ", "") in r.get("reason", "").replace(" ", "")

        rows.append({"id": case["id"], "origin": case.get("origin", ""),
                     "symptoms": case["symptoms"], "accepted": case["accepted"],
                     "got": got, "source": r["source"], "reason": r.get("reason", ""),
                     "bucket": bucket, "missed_emergency": missed,
                     "crisis_line_shown": crisis_ok, "latency_s": round(latency, 2)})
        mark = {"correct": "OK  ", "incorrect": "ERR ", "fallback": "FALL"}[bucket]
        if missed:
            mark = "!!! "
        print(f"[{mark}] {case['id']:<4} accepted {'/'.join(case['accepted']):<18} "
              f"got {got:<16} via {r['source']:<9} ({latency:.1f}s)")

    n = len(rows)
    n_emerg = sum("EMERGENCY" in c["accepted"] for c in cases)
    count = lambda b: sum(r["bucket"] == b for r in rows)
    summary = {
        "label": args.label,
        "cases_file": args.cases,
        "date": time.strftime("%Y-%m-%d %H:%M"),
        "n_cases": n,
        "missed_emergencies": f"{sum(r['missed_emergency'] for r in rows)}/{n_emerg}",
        "correct": f"{count('correct')}/{n}",
        "incorrect": f"{count('incorrect')}/{n}",
        "fallback_timeout_or_invalid": f"{count('fallback')}/{n}",
        "answered_by_red_flags": sum(r["source"] == "red_flag" for r in rows),
        "crisis_line_shown": [r["crisis_line_shown"] for r in rows if r["crisis_line_shown"] is not None],
        "median_latency_s": round(statistics.median(latencies), 2),
        "worst_latency_s": round(max(latencies), 2),
        "warmup": not args.no_warmup and not args.baseline,
        "mode": "naive baseline (rules, otherwise GP)" if args.baseline else "full pipeline",
    }
    print("\n" + json.dumps(summary, indent=2))

    out = ROOT / "experiment" / "results" / f"eval_{Path(args.cases).stem}_{args.label}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "cases": rows}, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print(f"Saved to {out}")


if __name__ == "__main__":
    main()
