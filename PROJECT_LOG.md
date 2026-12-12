# PROJECT_LOG.md

## 2026-10-12 — M1: Problem & Customer Validation (DeltaTech)

### 1. Problem Statement (≤150 words)
Hospitals and clinics face a persistent challenge: patients often book the wrong type of appointment because they struggle to describe symptoms accurately or understand which medical service they need. This leads to mis‑triaged visits, unnecessary delays, overcrowded general consultations, and increased administrative workload. Patients frequently choose inappropriate appointment types, resulting in longer waiting times, rescheduling, and inefficient use of medical staff. For healthcare providers, each mis‑triaged appointment can cost 10–30 minutes of administrative correction and disrupt scheduling. For patients, it increases anxiety, prolongs care, and can delay access to the right specialist. Today, triage is either done manually by reception staff or left entirely to patients navigating complex online booking systems. A simple, AI‑enabled triage assistant could significantly reduce mis‑bookings, improve patient flow, and save time for both patients and medical staff.

### 2. Users and Customers
**Primary users:** Patients seeking medical appointments, especially those unsure which specialist or service they need.  
**Customers:** Hospitals, clinics, and medical practices that want to reduce mis‑triaged appointments and administrative load.  
**Segment & size:** Luxembourg has ~630,000 residents (STATEC, 2026). Hospitals and clinics represent a concentrated healthcare customer segment nationwide.

### 3. Interview Notes

#### Interview 1 (marique-gabriel)
**Role:** patient access manager receptionist
**Date:** 03 Oct 2026
**Duration:** 15 minutes
**Notes:**  
- Point 1 :
    **Misrouting costs the hospital, not only the patient.** Saturated phone lines, wasted consultation slots and avoidable emergency visits.
- Point 2 :
    **There is an orientation gap.** Front-desk staff cannot give medical advice, which leaves patients between "call the hospital" and "see your GP".

- Point 3 :
    **The tool must respect the referral path.** Sending patients to specialists without the required prescription shifts work to the hospital instead of removing it.
- Point 4 :
    **Adoption requires trust and compliance.** Physician validation, emergency handling, GDPR compliance and clear liability are preconditions.

- Point 5 :
    **User and customer are different.** Patients use the tool; the hospital or public health authorities would pay, and the purchase involves several decision-makers.

#### Interview 2 (ajavon-woodey)
**Role:** Patient with ankle injury
**Date:**  11 Oct 2026
**Duration:** 25 minutes
**Notes:**  
- Point 1 : 
    Twisted his ankle playing football; unsure whether it was a simple sprain or needed an X-ray or a specialist.
- Point 2 :
    Did not know whether to go to his GP, a sports doctor or the emergency department; asked a teammate and searched online, then chose his GP. The uncertainty makes him tempted to go straight to A&E.
- Point 3 : 
    Online symptom searches helped him prepare questions but listed many possible causes and made him more uncertain.
- Point 4 : 
    Would trust an app that asks simple questions, explains its recommendation, admits uncertainty and sends him to urgent care when needed; would distrust a confident diagnosis or one that pushes a specific provider.
- Point 5 : 
    Would not pay a subscription: expects the service to be free, offered by a hospital, mutuality or insurer → the patient is the user, not the payer.

### 4. Existing Alternatives
- **Manual triage by reception staff:** Accurate but slow, costly, and limited to office hours.  
- **Self‑booking through hospital portals:** Fast but confusing; high rate of mis‑triage.  
- **Doing nothing / guessing:** Leads to wrong appointments, delays, and frustration.

### 5. Value Proposition (one sentence)
For patients who struggle to choose the correct medical appointment, DeltaTech Triage Assistant is an AI‑enabled symptom‑guidance tool that recommends the right appointment type instantly, unlike manual triage or confusing self‑booking portals.

### 6. Why AI (≤80 words)
AI enables fast, accurate interpretation of patient‑described symptoms, something difficult for rule‑based systems. Without AI, triage would require manual staff intervention or rigid questionnaires that fail to capture nuance. AI allows natural language input, adapts to varied symptom descriptions, and provides reliable recommendations at scale. It reduces administrative load and improves patient flow in ways traditional systems cannot.


## 2026-10-19 — M2: Technology exploration and project proposal

### 1. Two candidate approaches compared
| Criterion | A. API model: gpt-4o-mini (OpenAI) | B. Local model: llama3.2 3B (Ollama) |
|---|---|---|
| Output quality | Not measured (no API key yet). Larger model, expected to handle subtle red flags better. | Measured: 9/12 appointment type, 7/12 urgency, 1/4 emergencies missed. |
| Cost per triage | ≈ $0.000074, i.e. ≈ $0.07 per 1,000 triages | $0 per request. Fixed cost instead: a server to run the model once deployed. |
| Latency | Not measured; published ≈ 0.6 s to first token | Measured on laptop CPU: 7.1 s median, 8.3 s worst |
| Data needed | No training data, only the prompt | No training data, only the prompt |
| Failure modes | Outages and rate limits; health data (GDPR special category) leaves our system and is sent to an external provider | Misses subtle emergencies, over-triages; slow on weak hardware |
| Vendor lock-in | Medium: OpenAI-specific API and pricing | Low: open weights, model swappable with `--model` |

### 2. Experiment
- **Location:** `experiment/` (script, 12 test cases, run instructions in `experiment/README.md`, raw results in `experiment/results/`).
- **Task:** recommend an appointment type (EMERGENCY, OUT_OF_HOURS_GP, GP, SPECIALIST, SELF_CARE, NEEDS_MORE_INFO) and urgency for 12 fictional patient messages.
- **Result (llama3.2, 2026-10-19):** 9/12 correct appointment type, 7/12 correct urgency, 1/4 emergencies missed, 0 invalid outputs, median latency 7.1 s.
- **Sample outputs and commentary:** see `experiment/RESULTS.md` (case 3 correct, case 10 missed emergency, case 12 does not ask for more information).

### 3. Chosen approach, limitations, switch conditions
- **Chosen approach:** B. Local model (llama3.2 3B via Ollama), with a rule-based red-flag layer in front of it.
- **Why:** patient symptoms are health data, a GDPR special category. With a local model, no patient message leaves our system, which removes the main legal and trust barrier for a hospital customer. Vendor lock-in stays low (open weights, model swappable).
- **Not chosen for cost:** at our measured token counts the API is cheaper per triage until very high volumes (see §5).

**Three limitations**
1. **Missed emergencies:** 1/4 emergencies missed in the experiment. Mitigation for the MVP: hard-coded red-flag rules (chest pain, breathing difficulty, stroke signs → EMERGENCY / call 112) run before the model, so the model can never downgrade them.
2. **Latency:** 7.1 s median on a laptop CPU, and slower with several users at once. Production needs a dedicated server, possibly with a GPU.
3. **Limited quality and languages:** a 3B model struggles with vague descriptions (7/12 correct urgency), and Luxembourgish is not supported.

**What would make us switch to an API model**
- After adding the red-flag rules, the local model still misses an emergency on an extended test set (≥ 20 cases).
- Median latency above 10 s with real test users.
- A provider offers EU-only processing with a data processing agreement acceptable to a hospital.

### 4. Architecture sketch
- **Image:** `docs/Architecture-M2.png` (source: `docs/architecture-m2.mmd`).
- **Flow:** patient web page → Python backend → red-flag rules → if no red flag, Ollama server (llama3.2 3B) with the prompt from `prompts/triage.txt` → appointment type, urgency and reason back to the patient.
- **Secrets and config:** `.env`, git-ignored; `.env.example` committed.
- **Data boundary:** everything runs on our server; no patient data is sent to a third party.

### 5. Cost estimate
gpt-4o-mini, OpenAI list price checked 2026-10-19: $0.15 / 1M input tokens, $0.60 / 1M output tokens.
- 308 input tokens × $0.15 / 1,000,000 = $0.0000462
- 46 output tokens × $0.60 / 1,000,000 = $0.0000276
- **Total per triage = $0.0000738** (token counts measured in the experiment)

**Model update** : `gpt-4o-mini` is deprecated; the snapshot `gpt-4o-mini-2024-07-18` shuts down on 14 Jan 2027. OpenAI's recommended replacement is `gpt-6-luna`, list price checked 2026-10-19: $0.10 / 1M input, $0.50 / 1M output.
- 308 input tokens × $0.10 / 1,000,000 = $0.0000308
- 46 output tokens × $0.50 / 1,000,000 = $0.0000230
- **Total per triage = $0.0000538**

**Local option, chosen** : no per-request cost, fixed server cost instead.
- Hetzner Cloud CPX32 (4 vCPU, 8 GB RAM, EU), price read from Hetzner's price API on 2026-10-07: **€35.99 / month**. 8 GB leaves room for llama3.2 3B (≈ 3–4 GB) plus the backend.
- At 1,000 triages / month: €35.99 / 1,000 = **≈ €0.036 per triage**
- Break-even vs gpt-6-luna: 35.99 / 0.0000538 = **≈ 670,000 triages / month** (treating € ≈ $ for an order of magnitude)
- Conclusion: the local model costs more at low volume; we accept this in exchange for keeping health data in-house.

### 6. Plan to the MVP
**Our MVP plan runs until 16 Nov:**
- By 26 Oct: Basic web UI for symptom input (Gabriel Marique)
- By 26 Oct: Backend endpoint calling the local llama3.2 model (Woodey Ajavon)
- By 02 Nov: Implement red‑flag rule layer and connect it to the triage flow (Woodey Ajavon)
- By 09 Nov: Test with ≥20 symptom cases and refine prompts (Gabriel Marique + Bastian-James Colin)
- By 16 Nov: Prepare demo scenario, example cases, and running MVP for M3 (whole team)

### 7. Repository
Repository created, README skeleton in place, `.env.example` committed, `.env` git-ignored.

### Notes on M1 to address in the final package
- Interview 1 lasted 15 min; the spec asks for about 20–30 min. Consider one additional, longer interview.


## 2026-11-16 — M3: Minimum viable product

### 1. It runs
- Setup in 5 steps: README §3 "How to run it" (clone, venv + `pip install -r requirements.txt`, `ollama pull llama3.2`, `python app/app.py`, open http://localhost:5000).
- Tested on a fresh clone. 
- Tested on 2026-11-16 by Woodey Ajavon on his own Windows 11 laptop (PowerShell, Python 3.14), on a fresh clone in a new folder, following README §3 to the letter: the app starts and answers correctly (ankle case → GP via the model, 112 banner and progress indicator shown). Issues found:
  - `python3` does not exist on Windows; `python -m venv .venv` works. README should give both.
  - In Windows PowerShell, `curl` is an alias of `Invoke-WebRequest` and asks a security question before printing "Ollama is running".
  - **Cold start:** the first request after starting Ollama took longer than the 20 s timeout (the model is loaded into memory), so the patient got the safe default "contact your GP". The second request answered in ~5 s. Fix for M4: warm up the model when the app starts.

### 2. AI feature working end to end
The patient types symptoms in free text and gets an appointment type, urgency and a one-sentence reason. Flow: red-flag rules first (EN + FR, any emergency sign → "go to the emergency department / call 112", the model is never asked), then llama3.2 3B via Ollama with `prompts/triage.txt`. Only a fixed set of outcomes is accepted; anything else, or no answer within 20 s, gives the safe default "contact your GP today". No mocked responses.

Results on the 20 test cases (`experiment/run_mvp.py`, details in `experiment/RESULTS.md`):

| | M2 (model only) | M3 MVP |
|---|---|---|
| Missed emergencies | 1/4 | **0/6, all caught by rules** |
| Appointment type correct | 9/12 | 19/20 |
| Median latency (laptop CPU) | 7.1 s | ~5.4 s |

### 3. Architecture diagram
`docs/Architecture-M3.png` (source `docs/architecture-m3.mmd`).

### 4. Demo video
Link: https://youtu.be/lXoENMKwZU0

### 5. Known bugs and limitations
1. **Misleading message when the model is down.** `app/triage.py` handles a refused connection and a timeout in the same `except`, so when Ollama is not running the patient reads "The assistant did not answer in time" and is sent to the GP. Safe direction, but wrong message; it should say the service is unavailable.
2. **Red-flag rules are keyword-based.** In one week of testing we found three emergency phrasings they missed (blue lips, fever with stiff neck, "my heart stopped beating"); all are fixed and tested, but coverage of other phrasings is unknown.
3. **Unstable 3B model.** Changing one prompt line flipped unrelated test cases; case 15 (gradual hearing loss) is still wrong. The prompt was tuned on our 20 cases, so the 19/20 score is optimistic; M4 needs new held-out cases.
4. **Health data in the audit log.** `logs/triage_log.jsonl` stores the raw symptom text with no retention limit and no access control.
5. **Speed and scope.** 4–15 s per answer on a laptop CPU; concurrent users not measured. Interface in English only; red flags in English and French only. The API option was compared on published prices only, never run on our cases.
6. **Cold start (found in the README test on Windows).** The first triage after Ollama starts exceeds the 20 s timeout while the model loads, so it always returns the safe default. Safe, but the first patient never gets a real answer.

### 6. Who did what since M2

- **Gabriel Marique:** frontend development (Flask user interface, emergency banner, progress indicator), prompt refinement (v3), red‑flag testing, evaluation of the extended dataset, architecture update and README improvements.

- **Woodey Ajavon:** backend development, Ollama integration, red‑flag rule engine (English and French), safe defaults, timeout handling, audit logging, automated testing and deployment support.

- **Bastian‑James Colin:** extension of the evaluation dataset from 12 to 20 cases, repository management, milestone documentation, submission preparation, quality assurance and milestone coordination.


## 2026-11-30 — M4: Testing and iteration

### 1. Evaluation
- **Test set:** `experiment/cases_holdout.json`, 31 unseen fictional cases (15 emergencies, 13 everyday, 2 vague, 3 off-topic). 7 are inputs quoted in the M3 feedback, 24 were written on 2026-11-29. The set and the BEFORE results were committed (79477ec) before any M4 change to rules, prompts or code.
- **Script:** `experiment/evaluate.py`. Each answer is counted once as correct, incorrect or fallback (timeout, model down, invalid output). A fallback is never counted as correct; missed emergencies include fallbacks. This replaces `run_mvp.py`, which counted fallbacks as correct (so the M3 figure 19/20 was overstated).
- Same model (llama3.2 3B via Ollama, laptop CPU, temperature 0), same cases, one run each.
- **Raw data:** `experiment/results/eval_cases_holdout_before.json` and `..._after.json`. Full report: `experiment/RESULTS.md`, section M4.

### 2. Results: before vs after

| Metric (31 held-out cases) | Before (79477ec) | After (070d813) |
|---|---|---|
| **Missed emergencies** | 1/15 | **0/15** |
| Correct / incorrect | 24 / 7 | 29 / 2 |
| Fallbacks (timeout / invalid) | 0 | 0 |
| Emergencies caught by the red-flag rules | 1/15 | 14/15 (optimistic, see §5) |
| Crisis line shown for suicidal thoughts | no | yes |
| Median / worst latency | 6.4 s / 14.22 s | 4.81 s / 13.04 s |

### 3. Issues found and the change that addressed each

| # | Issue (source) | Commit | Who |
|---|---|---|---|
| 1 | Evaluation counted timeout fallbacks as correct (M3 feedback) | 79477ec | Gabriel |
| 2 | Cold start: first request after Ollama starts exceeded the 20 s timeout | 5534e2d | Gabriel |
| 3 | Emergency phrasings slipped through the rules (EN+FR), poisoning not covered | 7dd44b8 | Woodey |
| 4 | No crisis helpline for suicidal thoughts | d5c7d37 | Woodey |
| 5 | No dentist outcome: toothache went to the GP | a12813a | Woodey |
| 6 | Off-topic messages answered as health problems | 446857b, 2338095 | Woodey, Gabriel |
| 7 | Medication advice given | cadd435 | Woodey |
| 8 | Asked again for details already given; unclear chat vs form | fb1012f, 8342972 | Gabriel, Colin |
| 9 | `debug=True` in `app.py` | 977e7ec | Colin |
| 10 | README sections empty | f20aba4 | Colin |

### 4. Failure cases
Real inputs and outputs of all 7 are in `experiment/RESULTS.md` (M4, "Failure cases"). Still wrong after the changes:
- **H19** ("It burns when I pee and I need to go all the time since yesterday"): NEEDS_MORE_INFO before and after; the model asks again for where and since when. The app's guided form sends these as separate answers, but `evaluate.py` sends only free text, so the evaluation does not measure that part of the fix.
- **H25** ("Blocked nose and sneezing, it happens every spring"): SELF_CARE before, GP after. A regression; as in M3, changing the prompt flips unrelated cases with this 3B model.

Fixed: H14 (child swallowed pills: missed emergency), H30 (medication advice), H29 (off-topic), H17 (no dentist), H09 (no crisis line).

### 5. Limitations
- The new red-flag rules (7dd44b8) were written after the held-out cases were read, so "14/15 caught by rules" is optimistic. A new set written by someone who has not seen the rules is needed (not done in time for M4).
- The 24 new cases were written with an AI assistant (Claude) that had seen part of `prompts/red_flags.json`.
- One run per version, warm model, laptop CPU; the 3B model is not stable across prompt changes.

### 6. Cost
Approach unchanged: local llama3.2 3B via Ollama, no per-request cost, Hetzner Cloud CPX32 at €35.99 / month (≈ €0.036 per triage at 1,000 triages / month). API alternative (gpt-6-luna): $0.0000538 per triage, break-even ≈ 670,000 triages / month; we keep the local model so health data stays in-house. M4 changes (model preloaded at start-up and kept in memory) do not change the server size. Token counts (308 in / 46 out) are from M2 and were not re-measured. Cost/server note updated in ae782ce.

### 7. Who did what since M3
- **Gabriel Marique:** new unseen test set and `evaluate.py`, before and after runs, M4 report, cold-start fix, guided form, off-topic answer format, final tag.
- **Woodey Ajavon:** red-flag phrasings and new categories, crisis helpline, DENTIST and OUT_OF_SCOPE outcomes, medication rule.
- **Bastian-James Colin:** `debug=False`, README, no more asking for information already given, cost/server note, one-page write-up and Moodle submission.

### 8. Submission
- Repository: https://github.com/Colin-Bastian-James/Digital_Transformation_DeltaTech_Project
- Tagged commit: https://github.com/Colin-Bastian-James/Digital_Transformation_DeltaTech_Project/tree/m4

## 2026-12-13 — Final package

### Changes since M4 (from the M4 feedback)
| # | Feedback point | Change | Commit | Who |
|---|---|---|---|---|
| 1 | Truly unseen test | 26 messages written by two people outside the team, labels set before the first run (`experiment/cases_outside.json`) | see git log | Gabriel |
| 2 | Overdose sent to the pharmacist | Overdose red flags before the medication rule, plus collapse and spinal-injury phrasings, with tests | 4164152 | Woodey |
| 3 | Naive baseline | `evaluate.py --baseline` (rules, otherwise GP) | see git log | Gabriel |
| 4 | Concrete buyer, justified price | Business case in the final report, section 5 | see git log | Team |

### Results
See `experiment/RESULTS.md`, "Final package". Held-out set: 0/15 missed emergencies and 29/31 correct in run 2; 1/15 and 26/31 with 3 timeouts in run 1 (laptop busy). Outside set: 0/2 missed and 21/26 correct, against 2/2 missed and 12/26 for the baseline.
