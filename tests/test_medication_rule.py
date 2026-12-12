"""Tests for the medication-advice rule and its place in the pipeline.
Run from the repository root:  python -m unittest discover tests
No Ollama needed: the model is replaced by a stub that fails if it is called.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))

import triage  # noqa: E402
from medication_rule import check_medication_question  # noqa: E402

# Written by the team (M4), not taken from experiment/cases_holdout.json.
MUST_BLOCK = [
    "Is it safe to take aspirin and paracetamol together?",
    "How many paracetamol can I take in a day?",
    "Can I give ibuprofen to my 3 year old?",
    "Can I drink alcohol with my antibiotics?",
    "Which painkiller is best for back pain?",
    "What dose of vitamin D should I take?",
    "Est-ce que je peux prendre du Doliprane avec de l'ibuprofène ?",
    "Quelle dose d'antibiotique pour un enfant de 5 ans ?",
    "Combien de comprimés de paracétamol par jour ?",
]

MUST_NOT_BLOCK = [
    "I took paracetamol for my headache but it did not help",
    "My headache did not go away with ibuprofen, should I see a doctor?",
    "I need my blood pressure prescription renewed, I feel fine",
    "I have a sore throat and a fever since two days",
    "Can I book an appointment with a dermatologist?",
    "J'ai pris du paracétamol mais la fièvre ne baisse pas",
    # Symptom descriptions that caused false blocks in a first version of the rule
    "I take 2 tablets a day of my blood pressure medicine and I feel dizzy",
    "I took ibuprofen and paracetamol together and now my stomach hurts",
    "Depuis combien de jours dois-je attendre avant de voir un médecin ?",
    "J'ai pris mes médicaments ensemble ce matin et j'ai des vertiges",
    "I forgot my pills yesterday and now I have a migraine",
    "Should I take an X-ray of my ankle?",
]


class MedicationRuleTests(unittest.TestCase):
    def test_medication_questions_are_blocked(self):
        for text in MUST_BLOCK:
            with self.subTest(text=text):
                self.assertIsNotNone(check_medication_question(text))

    def test_symptom_messages_are_not_blocked(self):
        for text in MUST_NOT_BLOCK:
            with self.subTest(text=text):
                self.assertIsNone(check_medication_question(text))


class PipelineOrderTests(unittest.TestCase):
    """The rules answer without the model; red flags always win."""

    def setUp(self):
        self._ask, self._log = triage.ask_ollama, triage.log_triage
        def model_must_not_be_called(_):
            raise AssertionError("the model was called")
        triage.ask_ollama = model_must_not_be_called
        triage.log_triage = lambda *a, **k: None   # keep test runs out of the audit log

    def tearDown(self):
        triage.ask_ollama, triage.log_triage = self._ask, self._log

    def test_medication_question_gives_out_of_scope(self):
        r = triage.get_triage("How many paracetamol can I take in a day?")
        self.assertEqual(r["appointment_type"], "OUT_OF_SCOPE")
        self.assertEqual(r["source"], "medication_rule")
        self.assertIn("pharmacist", r["reason"])

    def test_overdose_question_is_an_emergency(self):
        """M4 feedback: an overdose hidden in a medicine question must not go to the pharmacist."""
        r = triage.get_triage("Can I take more paracetamol, I already took 8 today")
        self.assertEqual(r["appointment_type"], "EMERGENCY")
        self.assertEqual(r["source"], "red_flag")

    def test_overdose_is_still_an_emergency(self):
        r = triage.get_triage("I swallowed too many sleeping pills, how many is dangerous?")
        self.assertEqual(r["appointment_type"], "EMERGENCY")
        self.assertEqual(r["source"], "red_flag")


if __name__ == "__main__":
    unittest.main()
