"""Put release/WRITEUP.md into space/index.html (between the writeup markers), as HTML.

    uv run --no-project --with markdown==3.10 python realizationbench/demo/build_page.py

The page's own header and demo come first, so the writeup's title and "Try it" paragraph are left out.
"""

import re
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
WRITEUP = HERE.parent / "release" / "WRITEUP.md"
PAGE = HERE / "space" / "index.html"

text = WRITEUP.read_text()
body = text[text.index("## What and why"):]
lead = re.search(r"Team lead: @\w+", text).group(0)
html = markdown.markdown(body, extensions=["tables", "fenced_code"])
html = html.replace("<h2>", '<h2 style="margin-top:36px">', 1)
block = f"<!-- writeup:start -->\n<h2>Writeup</h2>\n<p><em>White Circle Halo Competition, track <code>ft-hf</code>. {lead}.</em></p>\n{html}\n<!-- writeup:end -->"
page = PAGE.read_text()
new = re.sub(r"<!-- writeup:start -->.*?<!-- writeup:end -->", lambda m: block, page, count=1, flags=re.S)
assert new != page or block in page
PAGE.write_text(new)
print(f"{PAGE.name}: writeup {len(html)} chars")
