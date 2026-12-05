"""Run the group experiment and export reusable evidence."""
import csv
import json
import platform
import os
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path
from statistics import mean, median
from time import perf_counter_ns

from .grammar import DATA_DIR, Rule, read_csv, tokenize, label_tokens
from .cyk import cyk_parse, make_index
from .patterns import identify_pattern, leaves
from .tree import restore_cfg, render_svg


def load_reference(path=DATA_DIR / "cnf_acuan.json"):
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    return {Rule(r["lhs"], tuple(r["rhs"])): r["id"] for r in cfg}


def write_csv(path, records):
    if not records:
        raise ValueError(f"Tidak ada baris untuk {path}.")
    with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def classification(scores):
    tp, fp, tn, fn = (scores[key] for key in ("TP", "FP", "TN", "FN"))

    def ratio(x, y):
        return x / y if y else None
    return {"TP": tp, "FP": fp, "TN": tn, "FN": fn,
            "akurasi": ratio(tp + tn, tp + fp + tn + fn),
            "presisi": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
            "f1": ratio(2 * tp, 2 * tp + fp + fn)}


def chart_records(parsed, words):
    for i in range(len(words)):
        for j in range(i, len(words)):
            cell = parsed.chart[i][j]
            references = []
            for symbol, bps in sorted(cell.items()):
                for bp in bps:
                    rule = f"{symbol} → {' '.join(bp.rule.rhs)}"
                    if bp.split is None:
                        references.append(f"{bp.rule_id} {rule}")
                    else:
                        b, c = bp.rule.rhs
                        k = bp.split
                        references.append(f"{bp.rule_id} {rule}, k={k+1}, {b}[{i+1},{k+1}] + {c}[{k+2},{j+1}]")
            yield {"i": i + 1, "j": j + 1,
                   "token": " ".join(words[i:j + 1]),
                   "nonterminal": ", ".join(sorted(cell)) or "∅",
                   "backpointer": " | ".join(references) or "—"}


def _source_counter(grammar):
    """Direct count on the original rules of this group, without CNF or CYK."""
    source = defaultdict(list)
    for rule in grammar.rules:
        if not rule.rhs:
            raise ValueError("Audit ini memakai CFG kelompok yang bebas produksi kosong.")
        source[rule.lhs].append(rule.rhs)

    @lru_cache(None)
    def get_count(symbol, seq):
        if symbol not in source:
            return int(seq == (symbol,))
        return sum(seq_count(rhs, seq) for rhs in source[symbol])

    @lru_cache(None)
    def seq_count(rhs, seq):
        if len(seq) < len(rhs):
            return 0
        if len(rhs) == 1:
            return get_count(rhs[0], seq)
        return sum(get_count(rhs[0], seq[:k]) * seq_count(rhs[1:], seq[k:])
                   for k in range(1, len(seq) - len(rhs) + 2))
    return lambda seq: get_count(grammar.start, seq)


def compare_cfg_cnf(grammar, cnf, sequences):
    alphabet = sorted(grammar.terminals)
    tested = {seq for seq in sequences if seq}
    for length in range(1, 5):
        tested.update(product(alphabet, repeat=length))
    original = _source_counter(grammar)
    ix = make_index(cnf)
    different, accepted = [], 0
    for seq in sorted(tested):
        old = original(seq)
        new = cyk_parse(seq, cnf, ix).parse_count()
        accepted += int(new > 0)
        if old != new:
            different.append({"kelas_kata": " ".join(seq), "parse_cfg": old, "parse_cnf": new})
    return {"jumlah_uji": len(tested), "diterima": accepted,
            "jumlah_perbedaan": len(different), "perbedaan": different}


def _timings(samples, cnf, index, repeats):
    measures = defaultdict(list)
    sizes = Counter(map(len, samples))
    for tags in samples:
        cyk_parse(tags, cnf, index)
    for _ in range(repeats):
        for tags in samples:
            start = perf_counter_ns()
            cyk_parse(tags, cnf, index)
            elapsed = perf_counter_ns() - start
            measures[len(tags)].append(elapsed / 1_000_000)
    return [
        {"panjang_token": n, "jumlah_kalimat": sizes[n],
         "jumlah_pengukuran": len(times),
         "mean_ms": round(mean(times), 8), "median_ms": round(median(times), 8)}
        for n, times in sorted(measures.items())
    ]


def evaluate(grammar, cnf, lexicon, dataset, out, repeats=80):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    index = make_index(cnf)
    scores = Counter()
    sequences, records, tree_audit = [], [], []
    adopted = {"P-01", "P-16", "P-21", "P-31", "P-35",
               "P-46", "P-52", "P-55", "P-61", "P-75"}
    matched_patterns = matched_category = 0
    row_ids = set()
    for row in read_csv(dataset):
        rid, text = row["id"], row["kalimat_bali"]
        if rid in row_ids:
            raise ValueError(f"ID kalimat ganda: {rid}.")
        row_ids.add(rid)
        words = tokenize(text)
        tags, unknown = label_tokens(words, lexicon)
        parsed = cyk_parse(tags, cnf, index) if not unknown else None
        result = bool(parsed and parsed.accepted)
        raw_count = parsed.parse_count() if result else 0
        tree = restore_cfg(parsed.selected_tree(words), cnf) if result else None
        structure = identify_pattern(tree, words)
        gold = int(row["gold_valid"])
        status = ("TP" if result else "FN") if gold else ("FP" if result else "TN")
        scores[status] += 1
        if words and not unknown:
            sequences.append(tags)
        predicted_pattern = structure["pola"] if structure else ""
        kind = structure["kategori_predikat"] if structure else ""
        spans = {s["fungsi"]: s for s in structure["fungsi"]} if structure else {}
        if status == "TP":
            matched_patterns += (predicted_pattern == row["gold_pola"])
            matched_category += (kind == row["tipe_predikat_target"])
        records.append({"id": rid, "kalimat_bali": text, "gold_valid": gold,
                        "prediksi": int(result), "status": status,
                        "pola_gold": row["gold_pola"], "pola_cyk": predicted_pattern,
                        "predikat": kind, "jumlah_parse": raw_count,
                        "S": spans.get("S", {}).get("teks", ""),
                        "P": spans.get("P", {}).get("teks", ""),
                        "Ket": spans.get("Ket", {}).get("teks", ""),
                        "token_tidak_dikenal": " ".join(unknown)})
        if rid in adopted:
            annotation = {key: row.get("gold_" + key.lower(), "") for key in ("S", "P", "Ket")}
            actual = {key: spans.get(key, {}).get("teks", "") for key in annotation}
            match = bool(tree and leaves(tree) == words and annotation == actual
                         and predicted_pattern == row["gold_pola"] and kind == row["tipe_predikat_target"])
            span_text = ", ".join(f"{s['fungsi']} {s['awal']}-{s['akhir']}" for s in spans.values())
            tree_audit.append({"id": rid, "pola_acuan": row["gold_pola"], "pola_cyk": predicted_pattern,
                               "span": span_text, "daun": " ".join(leaves(tree)) if tree else "",
                               "predikat": kind, "sesuai": int(match)})
        if rid in {"P-46", "N-03"} and parsed is not None:
            write_csv(out / f"chart_{rid}.csv", list(chart_records(parsed, words)))
            if tree is not None:
                render_svg(tree, out / f"pohon_{rid}.svg")

    if not records:
        raise ValueError("Dataset kosong.")
    if not sequences:
        raise ValueError("Dataset tidak memiliki kalimat bertoken yang dikenal.")
    write_csv(out / "prediksi.csv", records)
    if tree_audit:
        write_csv(out / "audit_pohon.csv", tree_audit)
    timings = _timings(sequences, cnf, index, repeats)
    write_csv(out / "waktu_cyk.csv", timings)
    metrics = classification(scores)
    metrics["kecocokan_pola_tp"] = matched_patterns
    metrics["kecocokan_kategori_tp"] = matched_category
    metrics["pohon_diperiksa"] = len(tree_audit)
    metrics["pohon_sesuai"] = sum(x["sesuai"] for x in tree_audit)
    metrics["jumlah_kalimat"] = len(records)
    ref = load_reference()
    metrics["audit_cnf"] = {
        "jumlah_cfg": len(grammar.rules), "jumlah_cnf": len(cnf.rules),
        "biner": sum(len(r.rhs) == 2 for r in cnf.rules),
        "terminal": sum(len(r.rhs) == 1 for r in cnf.rules),
        "sama_dengan_acuan": set(ref) == set(cnf.rules),
        **compare_cfg_cnf(grammar, cnf, sequences),
    }
    metrics["lingkungan"] = {"Python": platform.python_version(), "OS": platform.platform(),
                              "CPU": platform.processor() or os.environ.get("PROCESSOR_IDENTIFIER", ""),
                              "pengulangan": repeats, "pustaka": "pustaka standar Python"}
    (out / "ringkasan.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    write_csv(out / "cnf_hasil.csv", [
        {"id": rid, "ruas_kiri": rule.lhs, "ruas_kanan": " ".join(rule.rhs),
         "aturan_asal": ", ".join(sorted({o.rule_id for o in cnf.origins[rule]})),
         "jalur_unit": " | ".join(" → ".join(path) for path in sorted({o.unit_chain for o in cnf.origins[rule]}))}
        for rule, rid in sorted(cnf.rules.items(), key=lambda item: item[1])
    ])
    (out / "jejak_konversi.txt").write_text(
        "\n".join(f"{stage}: {description}" for stage, description in cnf.trace) + "\n",
        encoding="utf-8",
    )
    return metrics
