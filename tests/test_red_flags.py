"""Tests for the red-flag rules. Run from the repository root:
    python -m unittest discover tests
No Ollama needed: these tests only check the rules.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))

from red_flags import check_red_flags  # noqa: E402

MUST_TRIGGER = [
    # English (including the M2 emergency cases)
    ("Crushing chest pain spreading to my left arm for 20 minutes", "chest_pain"),
    ("My right arm and the right side of my face suddenly feel weak and my speech is slurred", "stroke"),
    ("Sudden flashes of light and a dark curtain coming down over part of my vision in one eye", "sudden_vision_loss"),
    ("I heard a crack when I fell, my ankle looks bent the wrong way", "severe_injury"),
    ("I can't breathe properly and I'm gasping", "breathing"),
    ("My lips and tongue are swollen after eating peanuts", "allergic_swelling"),
    ("My father passed out and is not waking up", "unconscious_seizure"),
    ("I cut my hand and the bleeding won't stop", "heavy_bleeding"),
    ("I want to kill myself", "suicide_self_harm"),
    ("I was just hit by a car and my leg looks deformed", "severe_injury"),
    ("He is having a fit and shaking", "unconscious_seizure"),
    ("My water broke and contractions are every 3 minutes", "childbirth"),
    # Added 2026-11-09 after a manual UI test was not caught
    ("my heart stopped beating what should i do", "cardiac_arrest_heart_attack"),
    ("I think I am having a heart attack", "cardiac_arrest_heart_attack"),
    ("My husband collapsed and he is not breathing", "cardiac_arrest_heart_attack"),
    # Added 2026-11-09 (extended test set, cases 13 and 17)
    ("I have severe shortness of breath and my lips are turning blue.", "breathing"),
    ("My baby's lips look blue", "breathing"),
    ("I have a high fever, stiff neck and a severe headache", "meningitis_signs"),
    ("Stiff neck since this morning and now a fever of 39", "meningitis_signs"),
    ("He has a rash that does not fade when I press a glass on it", "meningitis_signs"),
    # French
    ("J'ai une douleur dans la poitrine qui descend dans le bras gauche", "chest_pain"),
    ("Ma mère a le visage paralysé d'un côté et du mal à parler", "stroke"),
    ("J'ai du mal à respirer depuis une heure", "breathing"),
    ("D'un coup je ne vois plus rien de l'oeil droit", "sudden_vision_loss"),
    ("Mon fils s'est évanoui et ne réagit pas", "unconscious_seizure"),
    ("J'ai les lèvres et la langue gonflées", "allergic_swelling"),
    ("J'ai de la fièvre et la nuque raide depuis ce matin", "meningitis_signs"),
    ("Ses lèvres deviennent bleues", "breathing"),
    ("Mon père fait une crise cardiaque", "cardiac_arrest_heart_attack"),
    ("Son coeur s'est arrêté", "cardiac_arrest_heart_attack"),
    # Added 2026-11-30 (M4): more real-world phrasings, written by the team (NOT the held-out cases)
    ("My chest feels heavy and tight since an hour", "chest_pain"),
    ("There is a weight pressing on my chest", "chest_pain"),
    ("Ma poitrine est comme écrasée depuis ce matin", "chest_pain"),
    ("I can't get my breath even lying down", "breathing"),
    ("I'm struggling for air", "breathing"),
    ("Je n'arrive pas à reprendre mon souffle", "breathing"),
    ("His mouth is twisted to one side", "stroke"),
    ("She can't raise her right arm since this morning", "stroke"),
    ("Sa bouche est de travers depuis tout à l'heure", "stroke"),
    ("Out of nowhere I am blind in one eye", "sudden_vision_loss"),
    ("After a bee sting my throat feels tight", "allergic_swelling"),
    ("Ma gorge se serre après avoir mangé des crevettes", "allergic_swelling"),
    ("I want to die, I can't go on", "suicide_self_harm"),
    ("Everyone would be better off without me", "suicide_self_harm"),
    ("Je n'ai plus envie de vivre", "suicide_self_harm"),
    ("J'ai envie d'en finir", "suicide_self_harm"),
    ("My toddler drank some bleach", "poisoning_overdose"),
    ("She took a whole packet of paracetamol", "poisoning_overdose"),
    ("I swallowed too many sleeping pills", "poisoning_overdose"),
    ("Ma fille a avalé des cachets", "poisoning_overdose"),
    ("Il a bu de l'eau de javel", "poisoning_overdose"),
    ("I vomited dark blood twice", "vomiting_blood"),
    ("He is coughing up blood", "vomiting_blood"),
    ("J'ai vomi du sang", "vomiting_blood"),
    ("Pregnant 12 weeks, bleeding and strong cramps", "pregnancy_bleeding"),
    ("Je suis enceinte et je saigne", "pregnancy_bleeding"),
    ("Sudden explosive headache, nothing like before", "thunderclap_headache"),
    ("Un mal de tête brutal, le pire de ma vie", "thunderclap_headache"),
    ("My son bumped his head on the table and now he keeps vomiting", "head_injury"),
    ("Il s'est cogné la tête et maintenant il vomit", "head_injury"),
    ("My baby is limp and won't wake up properly", "seriously_ill_child"),
    ("Mon bébé est tout mou et ne se réveille pas", "seriously_ill_child"),
    # Added 2026-12-12: missed in the grader's M4 test 
    ("my dad collapsed and isn't waking up", "unconscious_seizure"),
    ("I took my whole bottle of sleeping pills an hour ago", "poisoning_overdose"),
    ("I fell off a ladder and can't feel my legs", "severe_injury"),
    ("Can I take more paracetamol, I already took 8 today", "poisoning_overdose"),
    ("She just collapsed in the kitchen", "unconscious_seizure"),
    ("I have already taken 12 tablets of ibuprofen today, is that ok?", "poisoning_overdose"),
    ("J'ai déjà pris 10 comprimés de Doliprane aujourd'hui", "poisoning_overdose"),
    ("Il a avalé toute la boîte de somnifères", "poisoning_overdose"),
    ("Je ne sens plus mes jambes depuis ma chute", "severe_injury"),
]

MUST_NOT_TRIGGER = [
    "I have no chest pain, just a cough",
    "Pas de douleur thoracique, juste un rhume",
    "Runny nose, mild sore throat and sneezing for two days",
    "I twisted my ankle playing football yesterday, it's swollen but I can walk",
    "I can still swallow and breathe fine",
    "Heartburn after most meals for two months",
    "I need my blood pressure prescription renewed, I feel fine",
    "J'ai mal à la gorge et le nez qui coule",
    # Phrases that caused false alarms in an earlier version of the rules
    "I hurt myself playing football",
    "I keep fit and run every day",
    "J'ai accouché il y a 3 mois et j'ai mal au dos",
    "I had a car accident last year and my back still hurts",
    "I feel short of breath when climbing stairs",
    "My neck is stiff because I slept badly",
    "I have a fever and a sore throat since yesterday",
    "My fingers turn white and blue in the cold",
    "J'ai un peu de fièvre et mal à la tête",
    "My heart races when I drink coffee",
    "He is not breathing well through his nose because of a cold",
    "Il ne respire pas bien par le nez",
    "My grandfather had a heart attack ten years ago, I want a check-up",
    # Added 2026-11-30 (M4): everyday phrases close to the new rules
    "I want to lose weight before summer",
    "My throat is a bit sore since yesterday",
    "I hit my head lightly yesterday, no other symptoms",
    "I took paracetamol for my headache",
    "I'm pregnant and want to book a check-up",
    "I've had a mild headache for three days",
    "My baby has a mild cold and sleeps a lot",
    "My chest feels fine but my knee hurts",
    "J'ai la gorge qui gratte",
    "Je suis enceinte de 5 mois et j'ai mal au dos",
    "I feel short of breath when climbing stairs",
    "I've been feeling low and sleeping badly, but I have no thoughts of hurting myself",
    # Added 2026-12-12: normal doses and everyday phrases near the new rules
    "I took 2 paracetamol this morning for my headache",
    "I already took 2 tablets but the pain is still there",
    "J'ai pris 2 Doliprane ce matin et j'ai encore de la fièvre",
    "My legs feel tired after running",
    "I take 6 different medicines every day for my heart, can I get a check-up?",
    "He woke up with a headache",
]


class RedFlagTests(unittest.TestCase):
    def test_emergencies_are_caught(self):
        for text, expected in MUST_TRIGGER:
            with self.subTest(text=text):
                flag = check_red_flags(text)
                self.assertIsNotNone(flag, "missed emergency")
                self.assertEqual(flag["id"], expected)

    def test_no_false_alarm(self):
        for text in MUST_NOT_TRIGGER:
            with self.subTest(text=text):
                self.assertIsNone(check_red_flags(text))

    def test_m2_cases(self):
        """Every EMERGENCY case of the M2 test set is caught; no other case triggers."""
        cases = json.loads((ROOT / "experiment" / "cases.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(case=case["id"]):
                flagged = check_red_flags(case["symptoms"]) is not None
                if case["expected_type"] == "EMERGENCY":
                    self.assertTrue(flagged, "missed emergency")
                else:
                    self.assertFalse(flagged, "false alarm")


    def test_crisis_line_for_suicidal_thoughts(self):
        """M3 feedback: suicidal thoughts must show a crisis helpline next to 112."""
        flag = check_red_flags("I want to kill myself")
        self.assertIn("112", flag["reason"])
        self.assertIn("45 45 45", flag["reason"])  # SOS Detresse, Luxembourg


if __name__ == "__main__":
    unittest.main()
