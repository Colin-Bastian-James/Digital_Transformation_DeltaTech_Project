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

A Flask web app, two rule layers and a local llama3.2 3B model served by Ollama. Every message goes through:

1. **Red-flag rules** (English and French, including overdoses): an emergency goes straight to 112, without the model. Suicidal thoughts also get the SOS Détresse line (45 45 45).
2. **Medication rule**: questions about medicines or doses go to a pharmacist (OUT_OF_SCOPE).
3. **Model** (loaded at start-up): must answer one of eight outcomes: EMERGENCY, OUT_OF_HOURS_GP, GP, SPECIALIST, DENTIST, SELF_CARE, NEEDS_MORE_INFO, OUT_OF_SCOPE.

An invalid answer, a failure or no answer within 20 s gives a safe default: contact your GP today. Every triage is logged on the server; no patient data leaves it.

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

Full version with sources: final report, section 5. Numbers marked (A) are our assumptions.

- **User:** a patient unsure where to go. **Buyer:** a hospital centre with an emergency department; first target the Centre Hospitalier de Luxembourg (CHL, 45,257 adult emergency patients in 2024). **Decider:** hospital management, with the head of the emergency department and the data protection officer.
- **Market:** Luxembourg's 4 hospital centres with an emergency department (CHL, CHEM, HRS, CHdN), 268,683 emergency visits in 2024. Next: the Greater Region.
- **Model and price:** licence of **€1,500 per month per hospital centre**, installed on the hospital's server or an EU server we rent; free for patients. Justification: 5 redirected patients a day (A) × 10 min of staff time (A) × €45/h (A) = €1,125 per month saved; at 7 a day the saving equals the price.
- **Unit economics (per hospital, per month):** server Hetzner CPX32 €35.99 (read 7 Oct 2026), support 4 h × €50 = €200 (A); gross margin €1,264 (84 %). An API model (gpt-6-luna, $0.0000538 per triage) is cheaper below 670,000 triages a month, but patient data would leave the hospital.
- **Fixed costs and break-even:** half-time developer €3,000 + insurance and legal €500 (A) = €3,500 per month, so **3 hospital centres** (3,500 / 1,264 = 2.8). Medical-device certification not priced.
- **Competitors:** status quo (phone, online search, emergency department), 112, Ada Health, Infermedica, Doctena (complementary).
- **Cold start and go-to-market:** free 3-month shadow-mode pilot in one hospital, then direct sales starting from the patient access manager we interviewed; about €2,000 of sales time per customer (A).
- **Risks:** a missed emergency, EU MDR and AI Act (high-risk), a market of 4 customers, languages.
- **Next 3 months, €50,000:** clinical review €10k, regulatory advice €10k, shadow pilot €12k, German/Portuguese/Luxembourgish €10k, load test and 200-case outside set €8k.
- **Scalability:** tested with one user at a time; concurrent load on one CPX32 is unknown.


## 9. AI tools the team used

| Tool | What for |
|---|---|
| llama3.2 3B (Ollama) | The product's triage model, not a development tool |
| Claude (Anthropic) | Backend, red-flag and medication rules and their tests (Woodey; the false alarms found are now test cases), evaluation scripts (`evaluate.py`, `m4_report.py`), drafting 24 of the 31 held-out cases (labelled in the file), the guided form and warm-up code, the architecture diagram, drafting the final report |
| ChatGPT (OpenAI) | Help with implementing code and with organising the team's work |
| Microsoft Copilot | Code suggestions while implementing |

Every AI output was read, run and corrected by a team member before it was committed. No AI tool was used to invent interview content, results or sources: every number comes from our scripts (`experiment/results/`) or a cited source. The first test cases (M2-M4, including 24 of the 31 held-out cases) were drafted with AI help and checked by the team; they are fictional and labelled as such. The later sets were written by people: the 26 outside messages and the grader's cases.


## 10. Who did what

### Gabriel Marique
- Conducted Interview 1
- Built the Flask user interface
- Refined prompts (v3)
- Evaluated the extended test dataset
- Created architecture documentation
- Improved README documentation
- Final package: outside test set, naive baseline, final evaluation, README sections 3-9, project log, final report, tag

### Woodey Ajavon
- Conducted Interview 2
- Built backend integration with Ollama
- Implemented red-flag rules
- Implemented timeout handling and safe defaults
- Added audit logging
- Created automated tests
- Final package: overdose and new red-flag rules with tests (4164152)
- Recorded both demo videos (M3 and final)

### Bastian‑James Colin
- Coordinated the team
- Created and maintained the repository
- Structured milestone documentation
- Extended the evaluation dataset from 12 to 20 cases
- Managed submissions and reports
- Performed quality assurance and repository coordination
- Final package: slides, licence, report checklist against the brief
