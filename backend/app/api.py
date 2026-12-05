"""Serve the validator through a local JSON API."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .cnf import cnf_convert
from .cyk import cyk_parse, make_index
from .evaluate import load_reference
from .grammar import label_tokens, load_grammar, load_lexicon, tokenize
from .patterns import identify_pattern
from .tree import restore_cfg

LEXICON = load_lexicon()
CNF = cnf_convert(load_grammar(), load_reference())
INDEX = make_index(CNF)
LOCAL_ORIGINS = {
    f"http://{host}:{port}"
    for host in ("127.0.0.1", "localhost")
    for port in (5173, 4173)
}


def render_branches(root):
    lines = [root.symbol]

    def walk(node, indent, last):
        label = node.symbol if node.word is None else f"{node.symbol} → {node.word}"
        lines.append(indent + ("└── " if last else "├── ") + label)
        child_indent = indent + ("    " if last else "│   ")
        for i, child in enumerate(node.children):
            walk(child, child_indent, i == len(node.children) - 1)

    for i, child in enumerate(root.children):
        walk(child, "", i == len(root.children) - 1)
    return "\n".join(lines)


def parse_sentence(sentence):
    words = tokenize(sentence)
    tags, unknown = label_tokens(words, LEXICON)
    response = {
        "accepted": False,
        "sentence": sentence,
        "tokens": words,
        "word_categories": [tag or None for tag in tags],
        "pattern": None,
        "segments": None,
        "predicate_category": None,
        "parse_tree": None,
        "diagnostic": None,
    }
    if not words:
        response["diagnostic"] = "Tidak ada token setelah kalimat dinormalisasi."
        return response
    if unknown:
        response["diagnostic"] = "Kata di luar leksikon: " + ", ".join(unknown) + "."
        return response

    parsed = cyk_parse(tags, CNF, INDEX)
    if not parsed.accepted:
        response["diagnostic"] = (
            f"Simbol awal {CNF.start} tidak ditemukan pada rentang 1–{len(words)}. "
            "Kalimat berada di luar cakupan grammar berpredikat NP."
        )
        return response

    tree = restore_cfg(parsed.selected_tree(words), CNF)
    syntax = identify_pattern(tree, words)
    return {
        **response,
        "accepted": True,
        "pattern": syntax["pola"],
        "segments": syntax["fungsi"],
        "predicate_category": syntax["kategori_predikat"],
        "parse_tree": render_branches(tree),
    }


class ParseHandler(BaseHTTPRequestHandler):
    def respond(self, status, data=None):
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else b""
        self.send_response(status)
        self.send_header("Vary", "Origin")
        origin = self.headers.get("Origin")
        if origin in self.server.allowed_origins:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
        if data is not None:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        if payload:
            try:
                self.wfile.write(payload)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def do_OPTIONS(self):
        self.respond(204 if self.path == "/parse" else 404)

    def do_POST(self):
        if self.path != "/parse":
            self.respond(404, {"diagnostic": "Endpoint tidak ditemukan."})
            return
        if self.headers.get_content_type() != "application/json":
            self.respond(415, {"diagnostic": "Gunakan Content-Type application/json."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0:
                raise ValueError
            body = json.loads(self.rfile.read(length))
        except (ValueError, UnicodeError):
            self.respond(400, {"diagnostic": "Body JSON tidak valid."})
            return
        sentence = body.get("sentence") if isinstance(body, dict) else None
        if not isinstance(sentence, str) or not sentence.strip():
            self.respond(400, {"diagnostic": "Masukkan kalimat Bahasa Bali untuk diperiksa."})
            return
        self.respond(200, parse_sentence(sentence))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--origin", action="append", default=[], help="Origin frontend tambahan.")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), ParseHandler) as server:
        server.allowed_origins = LOCAL_ORIGINS | set(args.origin)
        print(f"API validator tersedia di http://127.0.0.1:{server.server_port}/parse", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
