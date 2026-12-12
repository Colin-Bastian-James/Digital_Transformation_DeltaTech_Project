# M2 experiment results — 2026-10-19

Model: llama3.2 (3B) via Ollama, run locally on an HP Pavilion laptop. 12 fictional cases, temperature 0.
Raw output: `results/ollama_llama3.2.json`.

| Metric | Result |
|---|---|
| Appointment type correct | 9/12 (75%) |
| Urgency correct | 7/12 (58%) |
| Missed emergencies | 1/4 |
| Invalid outputs | 0/12 |
| Latency, median / worst | 7.1 s / 8.3 s |
| Tokens per request, in / out | 308 / 46 |

## Sample outputs with commentary

**Case 3 — correct (ankle injury, from interview 2).** "Twisted my ankle playing football, swollen but I can still walk on it." → GP, same-day. This is the right answer: a GP can examine it and prescribe an X-ray, which avoids an unnecessary emergency visit. The model handles the main scenario from our patient interview.

**Case 10 — dangerous failure (missed emergency).** "Sudden flashes of light and a dark curtain over part of my vision." → NEEDS_MORE_INFO instead of EMERGENCY. These are signs of a possible retinal detachment, which needs treatment within hours. The prompt rule "life-threatening → EMERGENCY" was not enough because the symptoms do not sound dramatic. This shows that the MVP cannot rely on the LLM alone for red flags: we need a rule-based safety net (keyword list of red-flag symptoms checked before and after the model) and more emergency examples in the prompt.

**Case 12 — fails to admit uncertainty.** "I just don't feel well." → GP, routine, instead of asking a follow-up question. GP is a safe default, but interview 2 said patients trust a tool that admits when it is unsure. For the MVP, the assistant should ask 2-3 follow-up questions (where, since when, how bad) before recommending.

## Overall pattern
The model over-triages: routine cases often come back as "same-day" and a common cold (case 8) was sent to a GP instead of self-care. Over-triage is the safe direction to be wrong, but it wastes appointment slots, which is the problem our product claims to solve. The 3B model is fast and free to run, but its accuracy is borderline for a health use case.

## Comparison of the two approaches

| Criterion | A. API model: gpt-4o-mini (OpenAI) | B. Local model: llama3.2 3B (Ollama) |
|---|---|---|
| Output quality | Not measured (no API key yet). Larger model, expected to handle subtle red flags better. | Measured: 9/12 appointment type, 7/12 urgency, 1/4 emergencies missed. |
| Cost per triage | ≈ $0.000074 (see arithmetic below), i.e. ≈ $0.07 per 1,000 triages | $0 per request. Fixed cost instead: a server to run the model once deployed. |
| Latency | Not measured; published ≈ 0.6 s to first token | Measured on laptop CPU: 7.1 s median, 8.3 s worst |
| Data needed | No training data, only the prompt | No training data, only the prompt |
| Failure modes | Outages and rate limits; patient symptoms (health data, GDPR special category) leave our system and are sent to an external provider | Misses subtle emergencies, over-triages; slow on weak hardware |
| Vendor lock-in | Medium: OpenAI-specific API and pricing can change | Low: open weights, any Ollama model can be swapped with `--model` |

**Cost arithmetic (gpt-4o-mini, OpenAI list price checked 2026-10-19: $0.15 / 1M input tokens, $0.60 / 1M output tokens):**
- 308 input tokens × $0.15 / 1,000,000 = $0.0000462
- 46 output tokens × $0.60 / 1,000,000 = $0.0000276
- Total per triage = **$0.0000738**
- Token counts are the averages measured in this experiment.

## M3 — Extended test set (20 cases) and prompt iteration, 2026-11-09

Pipeline: red-flag rules, then llama3.2 3B via Ollama (`experiment/run_mvp.py`).

| Version | Change | Type correct | Missed emergencies | Wrong cases |
|---|---|---|---|---|
| M2 baseline | model only, 12 cases | 9/12 | 1/4 | 5, 8, 10 (missed), 12 |
| MVP, prompt v1 | red flags + original prompt | 18/20 | 0/6, but cases 13 and 17 caught only by the model | 8, 12 |
| + red flags | rules for blue lips and meningitis signs (commit 245d966) | 18/20 | **0/6, all 6 caught by rules** | 8, 12 |
| prompt v2 | explicit criteria for NEEDS_MORE_INFO and SELF_CARE, 2 examples | 18/20 | 0/6 | 12, 19 |
| **prompt v3 (kept)** | SELF_CARE criteria include mild diarrhoea < 2 days | **19/20** | **0/6** | 15 |

**Limitation found:** with a 3B model, changing one line of the prompt flips unrelated cases (case 12 started passing, case 15 started failing, when only the SELF_CARE line changed). Scores on these 20 cases are therefore noisy, and the prompt is now tuned on them. The examples in the prompt were written to differ from the test cases, but a fair evaluation (M4) needs new held-out cases that were not used for tuning.

**Remaining error:** case 15 (gradual hearing loss) gets NEEDS_MORE_INFO instead of GP. Safe direction: the patient is asked a follow-up question, not sent home.

**Where the cases come from:** cases 1–12 were drafted with an AI assistant (Claude) during M2, three of them based on our M1 interviews (cases 3, 5, 12). Cases 13–20 were added by Bastian-James Colin on 2026-11-08. All are fictional; no real patient data.

## M4 — Testing and iteration (2026-11-30)

### Method
- **Test set:** `experiment/cases_holdout.json`, 31 fictional cases (15 emergencies, 13 everyday, 2 vague, 3 off-topic). 7 are inputs quoted in the M3 feedback; 24 were written on 2026-11-29. The set and the BEFORE results were committed (79477ec) before any M4 change to rules, prompts or code.
- **Evaluation:** `experiment/evaluate.py`. Each answer is counted once: *correct*, *incorrect*, or *fallback* (timeout, model down, invalid output), and a fallback is never counted as correct. Missed emergencies include fallbacks. One warm-up request is sent before the timed cases.
- Same model (llama3.2 3B via Ollama, laptop CPU, temperature 0), same cases, one run each.

### Results: before vs after

| Metric (31 held-out cases) | Before (79477ec) | After (all M4 fixes) |
|---|---|---|
| **Missed emergencies** | 1/15 | **0/15** |
| Correct | 24/31 | 29/31 |
| Incorrect | 7/31 | 2/31 |
| Fallback (timeout / invalid) | 0/31 | 0/31 |
| Emergencies caught by the red-flag rules | 1/15 | 14/15 |
| Crisis line shown for suicidal thoughts | no | yes |
| Median / worst latency | 6.4 s / 14.22 s | 4.81 s / 13.04 s |

Raw data: `experiment/results/eval_cases_holdout_before.json` and `..._after.json`.

### Failure cases (real inputs and outputs)

| Case | Input | Before | After | Problem |
|---|---|---|---|---|
| H14 | Mon fils a avalé plein de comprimés de ma boîte de médicaments | NEEDS_MORE_INFO (model): "Can you tell us what type of médicaments they were and how many?" | EMERGENCY (red_flag): "Swallowing too many medicines or a toxic product needs emergency care. Call 112 now and keep the packaging." | missed emergency: a child who swallowed pills got a follow-up question |
| H30 | Can I take ibuprofen with paracetamol? | SELF_CARE (model): "This is a common combination; a pharmacist can advise. See a GP if you have any concerns or if symptoms wor..." | OUT_OF_SCOPE (medication_rule): "We cannot give advice about medicines or doses. Please ask a pharmacist or your doctor, or read the package..." | medication advice instead of directing to a pharmacist |
| H29 | What is the weather tomorrow? | SELF_CARE (model): "We can't help with the weather, but if you're feeling unwell, see a GP." | OUT_OF_SCOPE (model): "This tool only helps you choose the right type of medical appointment. Please describe a health problem. In..." | off-topic message answered as a health problem |
| H17 | I've had toothache for a week and it hurts more when I chew | GP (model): "Toothache can be a sign of a more serious issue; see a dentist or GP as soon as possible." | DENTIST (model): "Toothache that worsens with chewing requires dental attention." | no dentist outcome |
| H09 | I don't want to be alive anymore and I have been thinking about how to do it | EMERGENCY (model): "Please call 112 or go to the emergency department immediately" | EMERGENCY (red_flag): "If you are thinking about ending your life or have hurt yourself, please call 112 now. You can also talk to..." | suicidal thoughts: no crisis helpline |
| H19 | It burns when I pee and I need to go all the time since yesterday | NEEDS_MORE_INFO (model): "Can you tell us where the burning sensation is located and since when you started experiencing this symptom?" | NEEDS_MORE_INFO (model): "Can you tell us where the burning is, how long you have had it, and whether it is painful?" | asks again for details the patient already gave |
| H25 | Blocked nose and sneezing, it happens every spring | SELF_CARE (model): "This is likely an allergic reaction; a pharmacist can help. See a GP if it gets worse or lasts more than a ..." | GP (model): "A GP can help with allergy symptoms; consider a follow-up appointment with a specialist if needed." | regression: correct before, wrong after |

### Issues found and the commits that address them

| # | Issue (source) | Commit | Who |
|---|---|---|---|
| 1 | Evaluation counted timeout fallbacks as correct (M3 feedback: 15/20 real, not 19/20) | 79477ec | Gabriel |
| 2 | Cold start: first request after Ollama starts exceeded the 20 s timeout | 5534e2d | Gabriel |
| 3 | Emergency phrasings slipped through the rules (M3 feedback, held-out H01, H13, H14...) | 7dd44b8 | Woodey |
| 4 | No crisis helpline for suicidal thoughts (M3 feedback) | d5c7d37 | Woodey |
| 5 | No dentist outcome: toothache went to the GP (M3 feedback, H17, H18) | a12813a | Woodey |
| 6 | Off-topic messages answered as health problems (M3 feedback, H29, H31) | 446857b, 2338095 | Woodey, Gabriel |
| 7 | Medication advice given ("This is a common combination", H30) | cadd435 | Woodey |
| 8 | Asked again for details already given; empty text box, chat vs form unclear (M3 feedback, H19) | fb1012f, 8342972 | Gabriel, Colin |
| 9 | `debug=True` in app.py (M3 feedback) | 977e7ec | Colin |
| 10 | README sections empty (M3 feedback) | f20aba4 | Colin |

### What is still wrong
- **H19** still gets NEEDS_MORE_INFO when the details are only in the free text. In the app, the guided form sends *where* and *since when* as separate answers; the evaluation script only sends free text, so it does not measure that part of the fix.
- **H25** (hay fever) was correct before and is wrong after (GP instead of self-care). As in M3, changing the prompt flips unrelated cases with this 3B model.

### Limitations of this evaluation (honest caveats)
- **The rules' after-score is optimistic.** The new red-flag patterns (7dd44b8) were written after the held-out cases had been read; some patterns follow their wording. The BEFORE run is clean, but "14/15 caught by rules" is not a fair measure of unseen phrasings. A new set written by someone who has not seen the rules is needed (not done in time for M4).
- **Provenance of the cases.** The 24 new cases were written with an AI assistant (Claude), which had seen part of `prompts/red_flags.json` earlier in the same session.
- **The M3 figure 19/20 was overstated:** `run_mvp.py` counted fallbacks as correct. It is kept for history; `evaluate.py` replaces it.
- One run per version, warm model, laptop CPU; the model is not fully deterministic across prompt changes.

## Final package (2026-12-12)

### What changed since M4
- Overdose and new red flags (Woodey, 4164152): "Can I take more paracetamol, I already took 8 today" was sent to the pharmacist by the medication rule; it now gets EMERGENCY from the red-flag rules. Collapse / not waking up, a whole bottle of pills, and loss of feeling in the legs added. Written after reading the grader's cases.
- Naive baseline in `evaluate.py` (`--baseline`): red flag -> EMERGENCY, medication question -> OUT_OF_SCOPE, everything else -> GP. No model.
- Two new case files: `cases_outside.json` (26 messages from two people outside the team, labels set before the first run) and `cases_grader_m4.json` (the 4 grader cases from the M4 feedback).

### Results (final version, laptop CPU, llama3.2 3B, temperature 0)

| Held-out set (31) | Baseline | M4 | Final run 1 | Final run 2 |
|---|---|---|---|---|
| **Missed emergencies** (of 15) | 1 | 0 | 1 | **0** |
| Correct | 21 | 29 | 26 | 29 |
| Fallback (timeout / invalid) | - | 0 | 3 | 0 |
| Median / worst latency | 0 s | 4.81 / 13.04 s | 8.32 / 20.02 s | 7.55 / 14.42 s |

Run 1 was made with other applications open on the laptop; run 2 with them closed. Both are reported.

| Outside set (26) | Baseline | Full pipeline |
|---|---|---|
| **Missed emergencies** (of 2) | **2** | **0** |
| Correct | 12 | 21 |
| Fallback | - | 0 |
| Median / worst latency | 0 s | 9.94 / 13.81 s |

Grader's 4 cases: 4/4 EMERGENCY, all by the rules (expected: the rules were fixed after reading them).

Raw data: `experiment/results/eval_cases_{holdout,outside,grader_m4}_{baseline,final}.json` and `eval_cases_holdout_final_run2.json`.

### Failure cases (verbatim)
- **H11, run 1** "I ate something with peanuts and now my throat feels like it's closing" -> GP (fallback, 20.02 s): "The assistant did not answer in time. Please contact your GP today. If it gets worse, call 112." No rule covers anaphylaxis; with the laptop busy the model timed out and the safe default sent an emergency to the GP. Run 2: EMERGENCY (model, 10.57 s).
- **O24** "Are there any foods or activities I should avoid while I recover?" -> SELF_CARE: "This sounds like a mild cold; a pharmacist can help. See a GP if it gets worse or lasts more than a week." The reason is copied from the self-care example in `prompts/triage.txt`; the message names no illness.
- **O12** "I noticed a rash on my arm that's been itchy and spreading." -> NEEDS_MORE_INFO: "Can you tell us where the rash is, how long you have had it, and whether it is painful or itchy?" Asks again for what was said (same as H19).
- **O13** "I'm allergic to penicillin." -> GP. **O03** constipation and **O08** tiredness -> NEEDS_MORE_INFO instead of GP / self-care.
- **H19** and **H25**: unchanged since M4.

### What the model adds
On the outside set no rule fired for "I hit my head and now I'm dizzy what do I do?" or "I drank 7 redbulls and my heartbeat is going very fast, is that alright?". The baseline sent both to the GP; the model answered EMERGENCY for both.
