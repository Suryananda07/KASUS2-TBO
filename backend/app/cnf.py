"""Convert CFG productions to CNF for nonempty token sequences."""
from collections import defaultdict, deque
from dataclasses import dataclass
from itertools import combinations
from .grammar import Grammar, Rule


@dataclass(frozen=True, order=True)
class Origin:
    rule_id: str
    original_lhs: str
    omitted: tuple[int, ...] = ()
    unit_chain: tuple[str, ...] = ()


@dataclass
class CNF:
    start: str
    terminals: frozenset[str]
    rules: dict[Rule, str]
    origins: dict[Rule, tuple[Origin, ...]]
    terminal_wrappers: dict[str, str]
    binary_helpers: frozenset[str]
    trace: tuple[tuple[str, str], ...]

    def assert_normal_form(self):
        nonterminals = {rule.lhs for rule in self.rules}
        if self.start not in nonterminals:
            raise ValueError("Tidak ada produksi produktif dari simbol awal.")
        for rule in self.rules:
            terminal = len(rule.rhs) == 1 and rule.rhs[0] in self.terminals
            binary = len(rule.rhs) == 2 and all(x in nonterminals for x in rule.rhs)
            if not (terminal or binary):
                raise ValueError(f"Aturan di luar CNF: {rule}")
        return self


def _fresh(base, used):
    symbol = base
    suffix = 2
    while symbol in used:
        symbol = f"{base}_{suffix}"
        suffix += 1
    used.add(symbol)
    return symbol


def _without_epsilon(productions):
    nullable = set()
    while True:
        enlarged = nullable | {rule.lhs for rule in productions if set(rule.rhs) <= nullable}
        if enlarged == nullable:
            break
        nullable = enlarged
    out = defaultdict(set)
    for rule, sources in sorted(productions.items()):
        optional = [i for i, x in enumerate(rule.rhs) if x in nullable]
        for size in range(len(optional) + 1):
            for omitted in combinations(optional, size):
                rhs = tuple(x for i, x in enumerate(rule.rhs) if i not in omitted)
                if rhs:
                    out[Rule(rule.lhs, rhs)].update(
                        Origin(o.rule_id, o.original_lhs, omitted, o.unit_chain) for o in sources
                    )
    return out, nullable


def _lift_terminals_and_binarize(productions, terminals, used):
    wrappers = {}
    helpers = set()
    out = defaultdict(set)
    for rule, sources in sorted(productions.items()):
        rhs = []
        for symbol in rule.rhs:
            if len(rule.rhs) > 1 and symbol in terminals:
                if symbol not in wrappers:
                    wrappers[symbol] = _fresh(f"T_{symbol}", used)
                symbol = wrappers[symbol]
            rhs.append(symbol)
        lhs = rule.lhs
        while len(rhs) > 2:
            helper = _fresh(f"X{len(helpers) + 1}", used)
            helpers.add(helper)
            out[Rule(lhs, (rhs[0], helper))].update(sources)
            lhs = helper
            rhs = rhs[1:]
        out[Rule(lhs, tuple(rhs))].update(sources)
    for terminal, wrapper in wrappers.items():
        out[Rule(wrapper, (terminal,))].add(Origin("TERM", wrapper))
    return out, wrappers, helpers


def _without_units(productions, nonterminals):
    links = defaultdict(set)
    direct = defaultdict(list)
    for rule, origins in sorted(productions.items()):
        if len(rule.rhs) == 1 and rule.rhs[0] in nonterminals:
            links[rule.lhs].add(rule.rhs[0])
        else:
            direct[rule.lhs].append((rule, origins))
    out = defaultdict(set)
    for lhs in sorted(nonterminals):
        queue = deque([(lhs, (lhs,))])
        while queue:
            node, path = queue.popleft()
            for rule, origins in direct[node]:
                out[Rule(lhs, rule.rhs)].update(
                    Origin(o.rule_id, o.original_lhs, o.omitted, path) for o in origins
                )
            for nxt in sorted(links[node] - set(path)):
                queue.append((nxt, (*path, nxt)))
    return out, sum(map(len, links.values()))


def _clean(productions, start, terminals):
    productive = set(terminals)
    while True:
        expanded = productive | {r.lhs for r in productions if set(r.rhs) <= productive}
        if expanded == productive:
            break
        productive = expanded
    live = {r: src for r, src in productions.items() if r.lhs in productive and set(r.rhs) <= productive}
    reachable = {start}
    while True:
        expanded = reachable | {s for r in live if r.lhs in reachable for s in r.rhs}
        if expanded == reachable:
            break
        reachable = expanded
    return {r: src for r, src in live.items() if r.lhs in reachable}


def cnf_convert(grammar: Grammar, reference_ids=None):
    """Return a CNF preserving membership for nonempty inputs.

    Omitted nullable positions and unit paths are carried as provenance. The
    parser for this assignment deliberately treats an empty sentence as invalid.
    """
    used = set(grammar.terminals | grammar.nonterminals)
    start = grammar.start
    initial = {r: {Origin(rid, r.lhs)} for r, rid in grammar.rules.items()}
    if any(start in r.rhs for r in initial):
        start = _fresh(f"{start}_start", used)
        initial[Rule(start, (grammar.start,))] = {Origin("START", start)}
    expanded, nullable = _without_epsilon(initial)
    lifted, wrappers, helpers = _lift_terminals_and_binarize(expanded, grammar.terminals, used)
    units_removed, number_of_units = _without_units(lifted, used - grammar.terminals)
    cleaned = _clean(units_removed, start, grammar.terminals)
    order = {symbol: i for i, symbol in enumerate(dict.fromkeys(r.lhs for r in grammar.rules))}
    sorted_rules = sorted(cleaned, key=lambda r: (order.get(r.lhs, len(order)), r.lhs, r.rhs))
    references = reference_ids or {}
    identifiers = {r: references.get(r, f"C{i:02d}") for i, r in enumerate(sorted_rules, 1)}
    if len(set(identifiers.values())) != len(identifiers):
        raise ValueError("ID CNF ganda dalam pemetaan.")
    trace = (
        ("START", f"Simbol awal: {start}"),
        ("DEL", f"Nonterminal nullable: {', '.join(sorted(nullable)) or 'tidak ada'}"),
        ("TERM", f"{len(wrappers)} simbol bantu terminal"),
        ("BIN", f"{len(helpers)} simbol bantu produksi biner"),
        ("UNIT", f"{number_of_units} produksi unit dihilangkan"),
        ("CLEAN", f"{len(cleaned)} produksi CNF dapat digunakan dari {start}"),
    )
    result = CNF(start, grammar.terminals, identifiers,
                 {r: tuple(sorted(o)) for r, o in cleaned.items()},
                 {wrapper: terminal for terminal, wrapper in wrappers.items()},
                 frozenset(helpers), trace)
    return result.assert_normal_form()
