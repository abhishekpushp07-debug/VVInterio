"""HJ5 CEO gate call: abstract / buddha / ganesh / god / goddess / statue / idol no longer block Pinterest pins; free sources keep the full list. 0 AI."""
import numpy as np
from PIL import Image

import hj5


def img():
    g = np.tile(np.linspace(40, 220, 2400, dtype=np.uint8), (2400, 1))  # a smooth gradient passes the brightness / contrast check
    return Image.fromarray(np.stack([g, g, g], -1))


def why(source, title):
    row = {"source": source, "width": 2400, "height": 2400, "hj_category": "sculptures"}
    return hj5.gate(row, img(), title, set(), [], "sha-x", "0" * 16)


def test_relaxed_words_pinterest_only():
    for t in ["Antique Golden Buddha Idol for Home Decor", "Minimal Abstract Knot Sculpture", "Brass Ganesh statue", "Goddess figurine"]:
        assert why("pinterest", t) is None, t
        assert why("unsplash", t) == "prefilter", t


def test_other_pinterest_gates_stay_on():
    assert why("pinterest", "Buddha poster with quote text") == "prefilter"
    assert why("pinterest", "Abstract sculpture in a temple") == "prefilter"
