"""Remove all inline-XBRL markup from a filing, keeping the visible HTML."""
import re, sys
from bs4 import BeautifulSoup, Comment

src, dst = sys.argv[1], sys.argv[2]
soup = BeautifulSoup(open(src, encoding="utf-8", errors="replace").read(), "lxml")
for t in soup.find_all(["ix:header", "ix:hidden", "ix:references", "ix:resources"]):
    t.decompose()
for t in soup.find_all(re.compile(r"^(ix|xbrli|link|xbrldi):")):
    t.unwrap()
for t in soup.find_all(True):
    for a in list(t.attrs):
        if a.lower().startswith(("xmlns", "contextref", "unitref", "ix", "xbrl")) or a.lower() in ("name", "format", "scale", "decimals", "sign"):
            del t.attrs[a]
for c in soup.find_all(string=lambda s: isinstance(s, Comment)):
    c.extract()
open(dst, "wb").write(str(soup).encode("ascii", "xmlcharrefreplace"))
