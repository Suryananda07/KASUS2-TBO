"""Loading and validating the grammar, lexicon, and evaluation data."""
from csv import DictReader
from dataclasses import dataclass
from pathlib import Path
import json
import re

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
PUNCTUATION = str.maketrans("", "", ".,!?;:")


@dataclass(frozen=True, order=True)
class Rule:
    lhs: str
    rhs: tuple[str, ...]


@dataclass(frozen=True)
class Grammar:
    start: str
    terminals: frozenset[str]
    rules: dict[Rule, str]

    @property
    def nonterminals(self) -> frozenset[str]:
        return frozenset(rule.lhs for rule in self.rules)


def load_grammar(path=DATA_DIR / "grammar.json"):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    rules = {Rule(r["lhs"], tuple(r["rhs"])): r["id"] for r in raw["rules"]}
    if len(rules) != len(raw["rules"]) or len(set(rules.values())) != len(rules):
        raise ValueError("Produksi atau ID aturan ganda.")
    grammar = Grammar(raw["start"], frozenset(raw["terminals"]), rules)
    if grammar.start not in grammar.nonterminals:
        raise ValueError("Simbol awal tidak memiliki produksi.")
    if grammar.nonterminals & grammar.terminals:
        raise ValueError("Terminal dan nonterminal harus berbeda.")
    known = grammar.nonterminals | grammar.terminals
    for rule in grammar.rules:
        if not set(rule.rhs) <= known:
            raise ValueError(f"Simbol tak didefinisikan pada produksi {rule}.")
    return grammar


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return list(DictReader(stream))


def load_lexicon(path=DATA_DIR / "lexicon.csv"):
    rows = read_csv(path)
    lexicon = {row["token"]: row["kelas_kata"] for row in rows}
    if len(rows) != len(lexicon):
        raise ValueError("Leksikon memuat token ganda.")
    return lexicon


def tokenize(text):
    return text.lower().translate(PUNCTUATION).split()


def label_tokens(tokens, lexicon):
    unknown = tuple(dict.fromkeys(word for word in tokens if word not in lexicon))
    return tuple(lexicon.get(word, "") for word in tokens), unknown
