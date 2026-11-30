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
- Full evaluation on the 20 test cases (needs Ollama): `python experiment/run_mvp.py`

## 4. Architecture

The DeltaTech MVP consists of a Flask web application, a rule-based emergency detection layer, and a local llama3.2 language model running through Ollama.

Patient messages are first checked against predefined red-flag rules in English and French. If an emergency symptom is detected, the system immediately recommends calling 112 or visiting the emergency department without consulting the model.

For non-emergency cases, the symptom description is sent to the llama3.2 3B model via Ollama. The model recommends one of six supported appointment types: EMERGENCY, OUT_OF_HOURS_GP, GP, SPECIALIST, SELF_CARE, or NEEDS_MORE_INFO.

Only predefined outcomes are accepted. Invalid outputs, connection failures, or model timeouts result in a safe fallback recommendation directing the user to contact a GP.

See `docs/Architecture-M3.png` for the system architecture diagram.


## 5. AI components: models, APIs, where the prompts live, data sources

### Models
- llama3.2 3B running locally through Ollama

### APIs
- Ollama local API (`http://localhost:11434`)
- No external AI APIs are used in the MVP

### Prompt location
- Main prompt: `prompts/triage.txt`

### Rule-based AI components
- Emergency red-flag detection (English and French)
- Fixed category validation
- Safe timeout and error handling

### Data sources
- 20 fictional patient cases stored in `experiment/cases.json`
- Cases inspired by interview findings collected during M1
- No real patient data is used


## 6. Evaluation: method, results, failure cases

### Method
The MVP was evaluated using 20 fictional patient symptom descriptions covering emergencies, GP consultations, specialist referrals, self-care situations, and cases requiring additional information.

### Results
- Appointment type accuracy: 19/20
- Missed emergencies: 0/6
- Median latency: 5.4 seconds

### Failure cases
- Gradual hearing loss was incorrectly classified.
- Prompt modifications occasionally changed unrelated outputs.
- Performance was measured on the same test set used to improve the rules and prompts, so future evaluation should use a separate validation set.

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
