"""Command-line validator for Balinese nominal-predicate sentences."""
import argparse
import json
from pathlib import Path

from .grammar import DATA_DIR, load_grammar, load_lexicon, tokenize, label_tokens
from .cnf import cnf_convert
from .cyk import cyk_parse, make_index
from .patterns import identify_pattern
from .tree import restore_cfg, render_text, render_svg
from .evaluate import chart_records, evaluate, load_reference


def show_sentence(text, lexicon, cnf, index, chart=False, svg=None):
    words = tokenize(text)
    if not words:
        print("Tidak valid: masukan kosong setelah tokenisasi.")
        return
    tags, unknown = label_tokens(words, lexicon)
    if unknown:
        print("Tidak valid. Token di luar leksikon:", ", ".join(unknown))
        return
    result = cyk_parse(tags, cnf, index)
    print("Token:", " ".join(f"{w}/{t}" for w, t in zip(words, tags)))
    if result.accepted:
        tree = restore_cfg(result.selected_tree(words), cnf)
        structure = identify_pattern(tree, words)
        print("Valid menurut CFG.", "Jumlah parse:", result.parse_count())
        print("Pola:", structure["pola"], "| Predikat:", structure["kategori_predikat"])
        for span in structure["fungsi"]:
            print(f"{span['fungsi']} [{span['awal']}–{span['akhir']}]: {span['teks']}")
        print(render_text(tree))
        if svg:
            render_svg(tree, svg)
            print(f"Pohon SVG: {svg}")
    else:
        print(f"Tidak valid menurut CFG. Simbol {cnf.start} tidak ada pada sel [1,{len(words)}].")
    if chart:
        for row in chart_records(result, words):
            print(f"[{row['i']},{row['j']}] {row['nonterminal']} | {row['backpointer']}")


def positive(value):
    n = int(value)
    if n <= 0:
        raise argparse.ArgumentTypeError("Harus bilangan bulat positif.")
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_subparsers(dest="command")
    validate = command.add_parser("parse", help="Jalankan CYK untuk satu kalimat.")
    validate.add_argument("kalimat")
    validate.add_argument("--chart", action="store_true", help="Tampilkan tabel dan backpointer.")
    validate.add_argument("--svg", type=Path, help="Simpan pohon valid ke SVG.")
    inspect = command.add_parser("evaluate", help="Jalankan seluruh eksperimen dan simpan keluarannya.")
    inspect.add_argument("--dataset", type=Path, default=DATA_DIR / "dataset.csv")
    inspect.add_argument("--out", type=Path, default=Path("hasil"))
    inspect.add_argument("--repeats", type=positive, default=80)
    args = parser.parse_args()

    grammar, lexicon = load_grammar(), load_lexicon()
    cnf = cnf_convert(grammar, load_reference())
    index = make_index(cnf)
    if args.command == "parse":
        show_sentence(args.kalimat, lexicon, cnf, index, args.chart, args.svg)
    elif args.command == "evaluate":
        print(json.dumps(evaluate(grammar, cnf, lexicon, args.dataset, args.out, args.repeats),
                         ensure_ascii=False, indent=2))
    else:
        print("Validator kalimat bahasa Bali berpredikat NP. Tekan Enter untuk keluar.")
        while True:
            try:
                sentence = input("Kalimat: ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not sentence:
                break
            show_sentence(sentence, lexicon, cnf, index)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
