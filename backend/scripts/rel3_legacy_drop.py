"""REL3 step 3: delete named obsolete legacy test functions (ast line ranges incl. decorators), leaving a one-line note in their place.
python scripts/rel3_legacy_drop.py tests/test_x.py "reason" test_a TestClass.test_b …"""
import ast
import sys


def drop(path, why, names):
    src = open(path).read().split("\n")
    tree = ast.parse("\n".join(src))
    spans = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef)):
            continue
        for ch in node.body:
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qual = ch.name if node is tree else f"{getattr(node, 'name', '')}.{ch.name}"
                if ch.name in names or qual in names:
                    start = min([ch.lineno] + [d.lineno for d in ch.decorator_list]) - 1
                    spans.append((start, ch.end_lineno, ch.col_offset, ch.name))
    missing = set(n.split(".")[-1] for n in names) - {s[3] for s in spans}
    assert not missing, missing
    for start, end, col, name in sorted(spans, reverse=True):
        src[start:end] = [" " * col + f"# {name}: deleted in REL3 — {why} (see rel3/findings.md)"]
    open(path, "w").write("\n".join(src))


if __name__ == "__main__":
    drop(sys.argv[1], sys.argv[2], sys.argv[3:])
