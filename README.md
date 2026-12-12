# Digital_Transformation_DeltaTech_Project

**Repository:** https://github.com/Colin-Bastian-James/Digital_Transformation_DeltaTech_Project

## 1. What it does

DeltaTech is an AI-assisted hospital appointment triage system that helps patients determine the appropriate type of healthcare appointment based on their symptoms. Using a combination of rule-based emergency detection and a local language model, the system guides patients towards emergency services, out-of-hours care, a GP, a specialist, self-care, or requests more information when symptoms are unclear. The goal is to reduce appointment misrouting, improve patient guidance, and reduce administrative workload for healthcare providers.


## 2. Users and value proposition

### Users
Patients seeking medical care who are unsure which healthcare service or appointment type they need.

### Customers
Hospitals, clinics, healthcare providers, and potentially health insurers seeking to reduce mis-triaged appointments and administrative workload.

### Value proposition
DeltaTech provides immediate appointment guidance using natural-language symptom descriptions. Unlike traditional booking portals, it helps patients navigate the healthcare system, reduces unnecessary emergency visits, and directs users toward the most appropriate level of care while maintaining patient safety through emergency red-flag detection.


## 3. How to run it

Requirements: Python 3.9+ and [Ollama](https://ollama.com). Tested on Linux (Fedora).

1. Clone the repository:
   ```bash
   git clone https://github.com/Colin-Bastian-James/Digital_Transformation_DeltaTech_Project.git
   cd Digital_Transformation_DeltaTech_Project
   ```
2. Create a virtual environment and install the dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Download the local model (about 2 GB) and make sure Ollama is running:
   ```bash
   ollama pull llama3.2
   curl http://localhost:11434      # should print "Ollama is running"; if not, run: ollama serve
   ```
4. Start the web app:
   ```bash
   python app/app.py
   ```
5. Open http://localhost:5000 and describe your symptoms.

No `.env` file is needed: the app uses Ollama at `http://localhost:11434` with `llama3.2` by default. To change this, set the `OLLAMA_URL` / `OLLAMA_MODEL` environment variables (see `.env.example`).

If Ollama is not running, the app still answers: emergency red flags work without the model, and other messages get the safe default ("contact your GP today").

**Optional checks**
- Red-flag tests (no Ollama needed): `python -m unittest discover tests`
- Final evaluation (needs Ollama): `python experiment/evaluate.py --cases experiment/cases_holdout.json --label final` (also `cases_outside.json`, `cases_grader_m4.json`)
- Naive baseline, rules otherwise GP (no Ollama needed): add `--baseline`

## 4. Architecture

The DeltaTech MVP consists of a Flask web application, a rule-based emergency detection layer, and a local llama3.2 language model running through Ollama.

Patient messages are first checked against predefined red-flag rules in English and French (including overdoses). If an emergency symptom is detected, the system immediately recommends calling 112 or visiting the emergency department without consulting the model; for suicidal thoughts it also shows the SOS Détresse line (45 45 45).

Next, a medication rule catches questions asking for advice about a medicine or a dose and sends the patient to a pharmacist (OUT_OF_SCOPE), again without the model.

Other messages are sent to the llama3.2 3B model via Ollama, which is loaded when the app starts and kept in memory. The model recommends one of eight outcomes: EMERGENCY, OUT_OF_HOURS_GP, GP, SPECIALIST, DENTIST, SELF_CARE, NEEDS_MORE_INFO or OUT_OF_SCOPE.

Only predefined outcomes are accepted. Invalid outputs, connection failures, or model timeouts result in a safe fallback recommendation directing the user to contact a GP.

See `docs/Architecture-final.png` for the system architecture diagram (source: `docs/architecture-final.mmd`).


## 5. AI components: models, APIs, where the prompts live, data sources

### Models
- llama3.2 3B running locally through Ollama

### APIs
- Ollama local API (`http://localhost:11434`)
- No external AI APIs are used in the MVP

### Prompt location
- Main prompt: `prompts/triage.txt`

### Rule-based AI components
- Emergency red-flag detection (English and French): `prompts/red_flags.json`
- Medication-question rule: `prompts/medication_questions.json`
- Fixed category validation
- Safe timeout and error handling

### Data sources
- `experiment/cases_holdout.json`: 31 held-out cases (15 emergencies)
- `experiment/cases_outside.json`: 26 messages written by two people outside the team
- `experiment/cases_grader_m4.json`: 4 cases from the M4 feedback
- `experiment/cases.json`: the 20 M3 cases, inspired by the M1 interviews
- No real patient data is used


## 6. Evaluation: method, results, failure cases

### Method
`experiment/evaluate.py` sends every case through the full pipeline. An answer is correct if it is in the case's accepted list; a timeout or invalid output (fallback) is never counted as correct. The main metric is **missed emergencies**. The naive baseline (`--baseline`) is the rules without the model: red flag -> EMERGENCY, medication question -> OUT_OF_SCOPE, everything else -> GP.

### Results (final version, laptop CPU)

| Set | Baseline | Final |
|---|---|---|
| Held-out, 31 cases: missed emergencies | 1/15 | **0/15** (run 2); 1/15 in run 1 (timeout) |
| Held-out: correct | 21/31 | 29/31 (run 2); 26/31 in run 1 |
| Outside the team, 26 cases: missed emergencies | 2/2 | **0/2** |
| Outside the team: correct | 12/26 | 21/26 |
| Median / worst latency | - | 7.55 / 14.42 s (held-out, run 2) |

Full tables and raw data: `experiment/RESULTS.md` ("Final package") and `experiment/results/`. The M3 figure 19/20 was overstated (fallbacks counted as correct, fixed in M4).

### Failure cases
- In run 1, with the laptop busy, an anaphylaxis (H11) timed out and got the safe default "contact your GP today".
- "Are there any foods or activities I should avoid while I recover?" got "This sounds like a mild cold": the model copied an example from the prompt.
- The model sometimes asks again for details already given (H19, O12).
- Prompt changes move unrelated answers (H25).

### Test case origin

The evaluation dataset consists of fictional patient scenarios created by the team.

Several cases were directly inspired by the user interviews conducted during M1, including ankle injuries, uncertainty about specialist referrals, and situations where the system should admit uncertainty.

No real patient records or personal health data were used.


## 7. Limitations, risks, privacy and ethics

### Limitations
- Performance has only been evaluated on a limited set of fictional cases.
- The system currently supports English and French emergency detection only.
- The local model may produce different outputs after prompt modifications.

### Risks
- Missed emergency symptoms could delay appropriate care.
- Slow model responses may increase user frustration.
- The system does not maintain conversational memory.

### Privacy
- Health information is sensitive data.
- The chosen local-model architecture ensures patient messages are processed locally and are not sent to third-party AI providers.

### Ethics
- The tool does not diagnose medical conditions.
- Recommendations are intended as appointment guidance only.
- Emergency situations always take priority through rule-based safety mechanisms.


## 8. Business case

### Customer

The primary customers are hospitals and healthcare providers that experience appointment misrouting, unnecessary emergency visits, and administrative overhead caused by patients booking the wrong type of appointment.

### Value

The system helps reduce:
- Incorrect appointment bookings
- Avoidable emergency department visits
- Time spent by staff redirecting patients
- Patient uncertainty during appointment booking

### Revenue model

DeltaTech could be offered as a subscription service to hospitals and clinics.

Example pricing:
- Small clinic: €99/month
- Medium healthcare provider: €299/month
- Large hospital: custom pricing

### Costs

The MVP runs locally using a llama3.2 model.

Current infrastructure estimate:
- Hetzner CPX32 server
- 4 vCPU
- 8 GB RAM
- €35.99/month

### Scalability

The current infrastructure estimate is based on a Hetzner CPX32 server (4 vCPU, 8 GB RAM, €35.99/month).

The MVP has been successfully tested with individual users but has not yet been benchmarked under concurrent load. Therefore, the number of simultaneous users that can be supported is currently unknown.

Capacity testing and performance benchmarking are planned as part of future development. These tests will measure response times, concurrent-user limits, and resource utilisation in order to validate whether the selected infrastructure is suitable for production deployment.

The cold-start issue identified during M3 has been mitigated by loading the model before accepting requests. However, scalability under real-world traffic remains untested.


## 9. AI tools the team used

The team used AI-assisted development tools throughout the project for coding assistance, documentation support, brainstorming, prompt refinement, debugging, and report drafting.

Tools used include:
- Microsoft Copilot
- ChatGPT
- Claude

All design decisions, implementation choices, testing, and final deliverables were reviewed and validated by the team.


## 10. Who did what

### Gabriel Marique
- Conducted Interview 1
- Built the Flask user interface
- Refined prompts (v3)
- Evaluated the extended test dataset
- Created architecture documentation
- Improved README documentation

### Woodey Ajavon
- Conducted Interview 2
- Built backend integration with Ollama
- Implemented red-flag rules
- Implemented timeout handling and safe defaults
- Added audit logging
- Created automated tests

### Bastian‑James Colin
- Created and maintained the repository
- Structured milestone documentation
- Extended the evaluation dataset from 12 to 20 cases
- Managed submissions and reports
- Performed quality assurance and repository coordination
