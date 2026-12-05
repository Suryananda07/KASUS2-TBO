"""Read syntactic functions and token ranges from a reconstructed tree."""
def identify_pattern(root, words):
    if root is None:
        return None
    spans = [
        {"fungsi": n.symbol, "awal": n.start + 1, "akhir": n.end + 1,
         "teks": " ".join(words[n.start:n.end + 1])}
        for n in root.children if n.symbol in {"S", "P", "O", "Pel", "Ket"}
    ]
    predicate = next((node for node in root.children if node.symbol == "P"), None)
    phrase = predicate.children[0].symbol if predicate is not None and predicate.children else None
    return {"pola": "–".join(s["fungsi"] for s in spans),
            "kategori_predikat": phrase, "fungsi": spans}


def leaves(node):
    if node.word is not None:
        return [node.word]
    return [word for child in node.children for word in leaves(child)]
