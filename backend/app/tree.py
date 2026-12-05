"""Reconstruct the report-facing CFG tree from one CNF backpointer tree."""
from html import escape
from pathlib import Path
from .cyk import Node


def restore_cfg(node, cnf):
    if node.word is not None:
        return node

    def original_children(child):
        if child.symbol in cnf.binary_helpers:
            return tuple(y for x in child.children for y in original_children(x))
        return (restore_cfg(child, cnf),)

    if node.symbol in cnf.terminal_wrappers:
        return node.children[0]
    children = tuple(y for child in node.children for y in original_children(child))
    candidates = cnf.origins[node.rule]
    origin = min(candidates, key=lambda o: (len(o.omitted), len(o.unit_chain), o.rule_id))
    chain = origin.unit_chain or (node.symbol,)
    restored = Node(chain[-1], node.start, node.end, node.rule, children)
    for parent in reversed(chain[:-1]):
        restored = Node(parent, node.start, node.end, None, (restored,))
    return restored


def render_text(root):
    lines = []

    def walk(node, depth):
        description = node.symbol if node.word is None else f"{node.symbol} {node.word}"
        lines.append("  " * depth + f"{description} [{node.start + 1}-{node.end + 1}]")
        for child in node.children:
            walk(child, depth + 1)
    walk(root, 0)
    return "\n".join(lines)


def render_svg(root, path):
    nodes, edges = [], []
    col_x, row_y = 190, 76
    next_leaf = 0

    def walk(node, depth):
        nonlocal next_leaf
        child_positions = [walk(child, depth + 1) for child in node.children]
        if child_positions:
            x = sum(p[0] for p in child_positions) / len(child_positions)
        else:
            x = 100 + next_leaf * col_x
            next_leaf += 1
        y = 33 + depth * row_y
        name = node.symbol if node.word is None else f"{node.symbol} {node.word}"
        nodes.append((x, y, escape(name)))
        edges.extend((x, y + 21, xx, yy - 21) for xx, yy in child_positions)
        return x, y

    walk(root, 0)
    w = 200 + max(0, next_leaf - 1) * col_x
    h = max(y for _, y, _ in nodes) + 35
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             f'<rect width="{w}" height="{h}" fill="white"/>',
             '<g stroke="#222" stroke-width="2" fill="white">']
    lines.extend(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>' for x1, y1, x2, y2 in edges)
    lines.extend(f'<rect x="{x-85}" y="{y-21}" width="170" height="42" rx="4"/>' for x, y, _ in nodes)
    lines.append('</g><g text-anchor="middle" fill="#111" font-family="Times New Roman" font-size="16">')
    lines.extend(f'<text x="{x}" y="{y+5}">{name}</text>' for x, y, name in nodes)
    lines.append("</g></svg>")
    Path(path).write_text("\n".join(lines), encoding="utf-8")
