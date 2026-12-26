import re
import sys
from pathlib import Path

import fitz

p = Path(sys.argv[1] if len(sys.argv) > 1 else "paper/main.pdf")
doc = fitz.open(p)
left = []
right = []
for page in doc:
    words = page.get_text("words")
    left.append(min(w[0] for w in words))
    right.append(page.rect.width - max(w[2] for w in words))
    assert "??" not in page.get_text()
# Springer centers the title and abstract within an inset on the first page.
# Verify its symmetry independently and compare body-page left edges.
body_left = left[1:] if len(left) > 1 else left
assert max(body_left) - min(body_left) < 0.1
assert max(abs(a - b) for a, b in zip(left, right, strict=True)) < 1
assert not re.search(
    "Overfull|undefined references|Label.s. may have changed",
    p.with_suffix(".log").read_text(errors="replace"),
)
print(
    len(doc),
    "pages. Left and right margins in points",
    [(round(a, 2), round(b, 2)) for a, b in zip(left, right, strict=True)],
)
