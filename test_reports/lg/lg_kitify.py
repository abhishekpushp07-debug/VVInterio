"""LG-B: swap hand-rolled surfaces for the shared LG kit classes (styling only). python lg_kitify.py <files…> [--dry]"""
import re
import sys

PAT = [
    # hand-rolled white cards / table wraps → kit glass card (same radius, same padding)
    (re.compile(r"\bborder border-sand bg-white/(?:40|50|55|60|65|70|75|80|85|90)\b"), "glass"),
    (re.compile(r"\bbg-white/(?:40|50|55|60|65|70|75|80|85|90) border border-sand\b"), "glass"),
    (re.compile(r"\bborder border-sand bg-white\b(?!/)"), "glass"),
    # loaders → LG skeleton
    (re.compile(r"\banimate-pulse (rounded-[\w\[\]\.]+) bg-paper-2\b"), r"lg-skeleton \1"),
    (re.compile(r"\banimate-pulse bg-paper-2 (rounded-[\w\[\]\.]+)\b"), r"lg-skeleton \1"),
]

dry = "--dry" in sys.argv
for f in [a for a in sys.argv[1:] if not a.startswith("--")]:
    s = open(f).read()
    n = 0
    for p, r in PAT:
        s, k = p.subn(r, s)
        n += k
    if n and not dry:
        open(f, "w").write(s)
    print(f, n)
