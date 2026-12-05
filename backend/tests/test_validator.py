import unittest
from collections import Counter

from backend.app.grammar import DATA_DIR, Grammar, Rule, label_tokens, load_grammar, load_lexicon, read_csv, tokenize
from backend.app.cnf import cnf_convert
from backend.app.cyk import cyk_parse, make_index
from backend.app.evaluate import load_reference, compare_cfg_cnf
from backend.app.patterns import identify_pattern, leaves
from backend.app.tree import restore_cfg


class TestValidator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg, cls.lex = load_grammar(), load_lexicon()
        cls.expected = load_reference()
        cls.cnf = cnf_convert(cls.cfg, cls.expected)
        cls.index = make_index(cls.cnf)

    def parse(self, sentence):
        words = tokenize(sentence)
        tags, oov = label_tokens(words, self.lex)
        self.assertFalse(oov)
        return words, cyk_parse(tags, self.cnf, self.index)

    def test_cnf_equals_group_reference(self):
        self.assertEqual(len(self.cfg.rules), 26)
        self.assertEqual(len(self.lex), 161)
        self.assertEqual(self.cnf.rules, self.expected)
        self.assertEqual(len(self.cnf.rules), 58)
        self.assertIs(self.cnf, self.cnf.assert_normal_form())

    def test_nullable_mixed_terminals_and_units(self):
        cfg = Grammar("K", frozenset({"Noun", "Adv_Wkt", "Adj"}), {
            Rule("K", ("S", "P", "Ket")): "1", Rule("S", ("Nom",)): "2",
            Rule("Nom", ("Noun",)): "3", Rule("P", ("Noun", "Noun")): "4",
            Rule("Ket", ("Adv_Wkt",)): "5", Rule("Ket", ()): "6",
        })
        cnf = cnf_convert(cfg)
        self.assertTrue(cyk_parse(("Noun",) * 3, cnf).accepted)
        self.assertTrue(cyk_parse(("Noun",) * 3 + ("Adv_Wkt",), cnf).accepted)
        self.assertFalse(cyk_parse(("Noun", "Noun"), cnf).accepted)
        self.assertFalse(cyk_parse(("Noun", "Noun", "Adj"), cnf).accepted)
        self.assertFalse(cyk_parse((), cnf).accepted)

    def test_known_positive(self):
        words, result = self.parse("Puniki buku satua.")
        self.assertTrue(result.accepted)
        self.assertEqual(result.parse_count(), 1)
        root = restore_cfg(result.selected_tree(words), self.cnf)
        self.assertEqual(leaves(root), words)
        structure = identify_pattern(root, words)
        self.assertEqual(structure["pola"], "S–P")
        self.assertEqual(structure["kategori_predikat"], "NP")
        self.assertEqual(structure["fungsi"][1]["teks"], "buku satua")

    def test_prefix_is_not_the_full_sentence(self):
        words, result = self.parse("Pande ring Tihingan.")
        self.assertIn("X1", result.chart[0][-1])
        self.assertNotIn("K", result.chart[0][-1])
        self.assertIsNone(result.selected_tree(words))

    def test_extension_and_ambiguous_parse(self):
        words, result = self.parse("I Meme pegawe kantor ring Denpasar.")
        self.assertEqual(result.parse_count(), 2)
        structure = identify_pattern(restore_cfg(result.selected_tree(words), self.cnf), words)
        self.assertEqual(structure["pola"], "S–P–Ket")
        self.assertEqual(structure["fungsi"][0]["teks"], "i meme")
        self.assertEqual(structure["fungsi"][2]["teks"], "ring denpasar")

    def test_out_of_scope_and_unknown_token(self):
        for sentence in ("Mbok titiang ring puskesmas.", "I Guru suba masatua."):
            _, result = self.parse(sentence)
            self.assertFalse(result.accepted)
        words = tokenize("Punika blargh.")
        _, unknown = label_tokens(words, self.lex)
        self.assertEqual(unknown, ("blargh",))
        self.assertEqual(tokenize("Dumun,  Bapak titiang guru."), ["dumun", "bapak", "titiang", "guru"])

    def test_all_150_frozen_predictions(self):
        scores, sequences = Counter(), []
        gold_cases = read_csv(DATA_DIR / "dataset.csv")
        for row in gold_cases:
            with self.subTest(row=row["id"]):
                words, result = self.parse(row["kalimat_bali"])
                self.assertEqual(int(result.accepted), int(row["acuan_cyk"]))
                self.assertEqual(result.parse_count(), int(row["acuan_jumlah_parse"]))
                if result.accepted:
                    syntax = identify_pattern(restore_cfg(result.selected_tree(words), self.cnf), words)
                    self.assertEqual(syntax["pola"], row["acuan_pola_cyk"])
                gold = int(row["gold_valid"])
                scores[gold, result.accepted] += 1
                sequences.append(result.tokens)
        self.assertEqual(scores, {(1, True): 75, (0, False): 64, (0, True): 11})
        audit = compare_cfg_cnf(self.cfg, self.cnf, sequences)
        self.assertEqual(audit["jumlah_uji"], 11171)
        self.assertEqual(audit["jumlah_perbedaan"], 0)


if __name__ == "__main__":
    unittest.main()
