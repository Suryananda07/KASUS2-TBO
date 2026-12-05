import unittest

from backend.app.api import parse_sentence


class TestApiResult(unittest.TestCase):
    def test_subject_predicate(self):
        result = parse_sentence("I Bapa pegawe kantor.")
        self.assertTrue(result["accepted"])
        self.assertEqual(result["word_categories"], ["Det_Art", "Noun", "Noun", "Noun"])
        self.assertEqual(result["pattern"], "S–P")
        self.assertEqual([span["teks"] for span in result["segments"]], ["i bapa", "pegawe kantor"])
        self.assertEqual(result["predicate_category"], "NP")
        self.assertIn("Det_Art → i", result["parse_tree"])
        self.assertIn("Noun → kantor", result["parse_tree"])

    def test_subject_predicate_adverbial(self):
        result = parse_sentence("Guru puniki wali kelas ring warsa puniki.")
        self.assertTrue(result["accepted"])
        self.assertEqual(result["pattern"], "S–P–Ket")
        self.assertEqual(result["segments"][2]["teks"], "ring warsa puniki")
        self.assertIn("Ket", result["parse_tree"])

    def test_rejections_have_diagnostics(self):
        cases = {
            "Pande ring Tihingan.": "di luar cakupan",
            "Punika blargh.": "blargh",
            "!?": "Tidak ada token",
        }
        for sentence, expected in cases.items():
            with self.subTest(sentence=sentence):
                result = parse_sentence(sentence)
                self.assertFalse(result["accepted"])
                self.assertIsNone(result["segments"])
                self.assertIsNone(result["parse_tree"])
                self.assertIn(expected, result["diagnostic"])
