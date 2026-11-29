"""DeltaTech Triage Assistant: web interface (MVP).

Run from the repository root:
    python app/app.py
then open http://localhost:5000
"""
import json
import threading
import time
import urllib.request

from flask import Flask, render_template, request

from triage import OLLAMA_MODEL, OLLAMA_URL, get_triage

app = Flask(__name__)

LABELS = {
    "EMERGENCY": "Emergency department, now",
    "OUT_OF_HOURS_GP": "On-call GP (maison médicale de garde)",
    "GP": "General practitioner",
    "SPECIALIST": "Specialist (with your referral)",
    "SELF_CARE": "Pharmacy and self-care, no appointment needed",
    "NEEDS_MORE_INFO": "Please add more detail",
    "DENTIST": "Dentist",
    "OUT_OF_SCOPE": "This tool can't help with that",
}

# Guided form (M3 feedback: an empty text box is intimidating, and the tool asked
# again for "where" and "since when"). The answers are added to the free text.
SINCE = {
    "": "",
    "today": "started today",
    "1-2 days": "for 1 to 2 days",
    "3-7 days": "for 3 to 7 days",
    "1-4 weeks": "for 1 to 4 weeks",
    "over a month": "for more than a month",
}
SEVERITY = {
    "": "",
    "mild": "mild (I can do my normal activities)",
    "moderate": "moderate (normal activities are difficult)",
    "severe": "severe (I cannot do my normal activities)",
}

URGENCY = {
    "emergency": "Now",
    "same-day": "Today",
    "routine": "In the next days",
}


WARMUP_PAYLOAD = json.dumps({"model": OLLAMA_MODEL, "prompt": "", "keep_alive": "10m"}).encode()


def warm_up_once(timeout: float = 120) -> bool:
    """Load the model into Ollama memory (an empty prompt only loads it).

    M3 bug: the first request after Ollama starts loads the model and took
    longer than the 20 s timeout, so the first patient got the safe default.
    Returns True if the model is loaded, False if Ollama did not answer.
    """
    try:
        req = urllib.request.Request(f"{OLLAMA_URL}/api/generate", data=WARMUP_PAYLOAD,
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=timeout).read()
        return True
    except Exception:  # noqa: BLE001 - if Ollama is down, triage still falls back safely
        return False


def keep_model_loaded():
    """Ping the model every 4 minutes: Ollama unloads an idle model after 5 minutes."""
    while True:
        time.sleep(240)
        warm_up_once()


def build_message(symptoms: str, where: str, since: str, severity: str) -> str:
    """Join the free text and the guided-form answers into one message."""
    parts = [symptoms.rstrip(". ")]
    if where:
        parts.append(f"Where: {where}")
    if SINCE.get(since):
        parts.append(f"Since: {SINCE[since]}")
    if SEVERITY.get(severity):
        parts.append(f"How bad: {SEVERITY[severity]}")
    return ". ".join(parts) + "."


@app.route("/", methods=["GET", "POST"])
def index():
    symptoms, result, warning = "", None, None
    form = {"where": "", "since": "", "severity": ""}

    if request.method == "POST":
        symptoms = request.form.get("symptoms", "").strip()
        form = {k: request.form.get(k, "").strip() for k in form}
        if len(symptoms) < 10:
            warning = "Please describe your symptoms in a few words."
        else:
            message = build_message(symptoms, form["where"], form["since"], form["severity"])
            result = get_triage(message)
            # Models do not always respect casing (seen in the M2 experiment).
            result["appointment_type"] = str(result.get("appointment_type", "")).upper()
            result["urgency"] = str(result.get("urgency", "")).lower()
            if result["appointment_type"] not in LABELS:
                result["appointment_type"] = "NEEDS_MORE_INFO"

    return render_template("index.html", symptoms=symptoms, result=result,
                           warning=warning, labels=LABELS, urgency=URGENCY,
                           form=form, since_options=SINCE, severity_options=SEVERITY)


if __name__ == "__main__":
    # Load the model BEFORE accepting patients, so the first one gets a real answer.
    print(f"Loading the model {OLLAMA_MODEL} into Ollama (can take up to a minute)...", flush=True)
    start = time.perf_counter()
    if warm_up_once():
        print(f"Model loaded in {time.perf_counter() - start:.0f} s.", flush=True)
    else:
        print("WARNING: Ollama did not answer. Is it running? (ollama serve) "
              "The app will start, but answers will use the safe default.", flush=True)
    threading.Thread(target=keep_model_loaded, daemon=True).start()
    app.run(debug=False, port=5000)
