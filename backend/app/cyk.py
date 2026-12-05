"""CYK membership, backpointers and deterministic parse selection."""
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from .grammar import Rule


@dataclass(frozen=True)
class Backpointer:
    rule: Rule
    rule_id: str
    split: int | None = None


@dataclass(frozen=True)
class Node:
    symbol: str
    start: int
    end: int
    rule: Rule | None
    children: tuple["Node", ...] = ()
    word: str | None = None


@dataclass
class ParseResult:
    chart: list
    tokens: tuple[str, ...]
    start: str

    @property
    def accepted(self):
        return bool(self.tokens and self.start in self.chart[0][-1])

    def parse_count(self):
        @lru_cache(None)
        def count(symbol, i, j):
            value = 0
            for entry in self.chart[i][j].get(symbol, ()):
                if entry.split is None:
                    value += 1
                else:
                    b, c = entry.rule.rhs
                    value += count(b, i, entry.split) * count(c, entry.split + 1, j)
            return value
        return count(self.start, 0, len(self.tokens) - 1) if self.accepted else 0

    def selected_tree(self, words):
        if not self.accepted:
            return None

        def grow(symbol, i, j):
            ptr = min(self.chart[i][j][symbol], key=lambda b: (
                b.split if b.split is not None else -1, b.rule_id
            ))
            if ptr.split is None:
                leaf = Node(self.tokens[i], i, i, None, word=words[i])
                return Node(symbol, i, j, ptr.rule, (leaf,))
            left, right = ptr.rule.rhs
            return Node(symbol, i, j, ptr.rule,
                        (grow(left, i, ptr.split), grow(right, ptr.split + 1, j)))
        return grow(self.start, 0, len(self.tokens) - 1)


def make_index(cnf):
    terminal, binary = defaultdict(list), defaultdict(list)
    for rule, rid in sorted(cnf.rules.items(), key=lambda pair: pair[1]):
        if len(rule.rhs) == 1:
            terminal[rule.rhs[0]].append(Backpointer(rule, rid))
        else:
            binary[rule.rhs].append((rule, rid))
    return terminal, binary


def cyk_parse(tokens, cnf, index=None):
    tokens = tuple(tokens)
    terminal, binary = index if index is not None else make_index(cnf)
    n = len(tokens)
    chart = [[defaultdict(list) for _ in range(n)] for _ in range(n)]
    for i, token in enumerate(tokens):
        for bp in terminal.get(token, ()):
            chart[i][i][bp.rule.lhs].append(bp)
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            for k in range(i, j):
                for b in chart[i][k]:
                    for c in chart[k + 1][j]:
                        for rule, rid in binary.get((b, c), ()):
                            chart[i][j][rule.lhs].append(Backpointer(rule, rid, k))
    return ParseResult(chart, tokens, cnf.start)
