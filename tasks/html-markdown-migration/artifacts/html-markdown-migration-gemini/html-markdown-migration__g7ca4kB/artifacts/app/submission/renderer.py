"""Robust HTML-to-Markdown migration renderer preserving supported semantics."""
import re
import string
from urllib.parse import urljoin

from htmltree import Node, parse_fragment

IGNORED = {"script", "style", "template"}
WRAPPERS = {"div", "section", "article"}
INLINE = {"span", "strong", "b", "em", "i", "del", "s", "code", "br", "a", "img"}
BLOCKS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote",
          "ul", "ol", "li", "pre", "hr", "table"}

UNRESERVED_OR_URL = set(string.ascii_letters + string.digits + ";/?:@&=+$,-_.!~*'()#")
HEX_DIGITS = set(string.hexdigits)

def url_normalize(url):
    res = []
    i = 0
    n = len(url)
    while i < n:
        c = url[i]
        if c == "%" and i + 2 < n and url[i+1] in HEX_DIGITS and url[i+2] in HEX_DIGITS:
            res.append(url[i:i+3])
            i += 3
        elif c in UNRESERVED_OR_URL:
            res.append(c)
            i += 1
        else:
            res.append(f"%{ord(c):02X}")
            i += 1
    return "".join(res)

def literal_text(nodes):
    res = []
    for node in nodes:
        if isinstance(node, str):
            res.append(node)
        elif node.tag not in IGNORED:
            res.append(literal_text(node.children))
    return "".join(res)

class Renderer:
    def __init__(self, base_url):
        self.base_url = base_url

    def escape_text(self, text, table=False):
        text = text.replace("\\", "\\\\")
        text = text.replace("*", "\\*")
        text = text.replace("_", "\\_")
        text = text.replace("[", "\\[")
        text = text.replace("]", "\\]")
        text = text.replace("<", "\\<")
        text = text.replace(">", "\\>")
        text = text.replace("~", "\\~")
        text = text.replace("`", "\\`")
        text = text.replace("#", "\\#")
        text = text.replace("&", "\\&")
        if table:
            text = text.replace("|", "\\|")
        return text

    def escape_alt(self, text, table=False):
        text = text.replace("\\", "\\\\")
        text = text.replace("[", "\\[")
        text = text.replace("]", "\\]")
        if table:
            text = text.replace("|", "\\|")
        return text

    def destination(self, target):
        joined = urljoin(self.base_url, target or "")
        return "<" + url_normalize(joined) + ">"

    def title(self, value, table=False):
        if not value:
            return ""
        val = value.replace("\\", "\\\\").replace('"', '\\"')
        if table:
            val = val.replace("|", "\\|")
        return ' "' + val + '"'

    def code_span(self, content, table=False):
        if table:
            content = content.replace("|", "\\|")
        runs = set(len(run) for run in re.findall(r"`+", content))
        fence_len = 1
        while fence_len in runs:
            fence_len += 1
        fence = "`" * fence_len
        if content.strip(" ") == "":
            return fence + content + fence
        return fence + " " + content + " " + fence

    def inline(self, children, table=False):
        state = {"space": True}
        active_styles = set()

        def wrap_spaces(content, opening, closing):
            core = content.strip(" ")
            if not core:
                return content
            return (
                (" " if content.startswith(" ") else "")
                + opening + core + closing
                + (" " if content.endswith(" ") else "")
            )

        def render(node):
            if isinstance(node, str):
                text = " ".join(node.split())
                if not text:
                    if not state["space"]:
                        state["space"] = True
                        return " "
                    return ""
                lead = " " if not state["space"] and node[:1].isspace() else ""
                trail = " " if node[-1:].isspace() else ""
                state["space"] = bool(trail)
                return lead + self.escape_text(text, table=table) + trail

            tag = node.tag
            if tag in IGNORED:
                return ""
            if tag == "code":
                state["space"] = False
                return self.code_span(literal_text(node.children), table=table)
            if tag == "br":
                state["space"] = True
                return "\\\n"
            if tag == "img":
                state["space"] = False
                alt = self.escape_alt(node.attrs.get("alt") or "", table=table)
                src = node.attrs.get("src") or ""
                t = node.attrs.get("title") or None
                return "![" + alt + "](" + self.destination(src) + self.title(t, table=table) + ")"
            if tag == "a":
                href = node.attrs.get("href") or ""
                t = node.attrs.get("title") or None
                closing = "](" + self.destination(href) + self.title(t, table=table) + ")"
                content = render_children(node.children)
                state["space"] = content.endswith(" ")
                return wrap_spaces(content, "[", closing)
            if tag == "span":
                return render_children(node.children)

            style = {"strong": "strong", "b": "strong", "em": "em", "i": "em", "del": "del", "s": "del"}.get(tag)
            repeated_style = style is not None and style in active_styles
            if style is not None:
                active_styles.add(style)
            content = render_children(node.children)
            if style is not None and not repeated_style:
                active_styles.remove(style)
            if repeated_style:
                return content
            state["space"] = content.endswith(" ")
            if tag in {"strong", "b"}:
                return wrap_spaces(content, "**", "**")
            if tag in {"em", "i"}:
                return wrap_spaces(content, "_", "_")
            if tag in {"del", "s"}:
                return wrap_spaces(content, "~~", "~~")
            return content

        def render_children(nodes):
            pieces = []
            for child in nodes:
                if isinstance(child, Node) and child.tag == "br" and pieces:
                    pieces[-1] = pieces[-1].rstrip(" ")
                rendered = render(child)
                pieces.append(rendered)
            return "".join(pieces)

        return render_children(children).strip(" ")

    def escape_block_start(self, text):
        text = re.sub(r"^([-+])", r"\\\1", text)
        text = re.sub(r"^(\d+)([.)])(\s|$)", r"\1\\\2\3", text)
        return text

    def code_block(self, node):
        content = literal_text(node.children).replace("\r\n", "\n")
        if not content.endswith("\n"):
            content += "\n"
        code_nodes = [c for c in node.children if isinstance(c, Node) and c.tag == "code"]
        language = ""
        if code_nodes:
            for name in (code_nodes[0].attrs.get("class") or "").split():
                if name.startswith("language-") and name[9:]:
                    language = name[9:]
                    break
        runs = [len(run) for run in re.findall(r"`+", content)]
        longest = max(runs or [0])
        fence = "`" * max(3, longest + 1)
        return fence + language + "\n" + content + fence

    def table_block(self, node):
        rows = []
        def collect(children):
            for child in children:
                if isinstance(child, str) or (isinstance(child, Node) and child.tag in IGNORED):
                    continue
                if child.tag == "tr":
                    rows.append([
                        c for c in child.children
                        if isinstance(c, Node) and c.tag in {"th", "td"}
                    ])
                elif child.tag in {"thead", "tbody", "tfoot"}:
                    collect(child.children)
        collect(node.children)
        if not rows:
            return ""
        header_cells = rows[0]
        alignments = {
            "left": ":---",
            "right": "---:",
            "center": ":---:"
        }
        delimiters = [
            alignments.get((cell.attrs.get("align") or "").lower(), "---")
            for cell in header_cells
        ]
        output = []
        output.append("| " + " | ".join(self.inline(cell.children, table=True) for cell in header_cells) + " |")
        output.append("| " + " | ".join(delimiters) + " |")
        for row in rows[1:]:
            output.append("| " + " | ".join(self.inline(cell.children, table=True) for cell in row) + " |")
        return "\n".join(output)

    def list_block(self, node, alternate=False):
        ordered = node.tag == "ol"
        start = int(node.attrs.get("start") or "1") if ordered else 1
        items = [
            child for child in node.children
            if isinstance(child, Node) and child.tag == "li"
        ]
        chunks = []
        for offset, item in enumerate(items):
            if ordered:
                delim = ") " if alternate else ". "
                marker = f"{start + offset}{delim}"
            else:
                marker = "+ " if alternate else "- "
            indent = " " * len(marker)
            item_content = self.blocks(item.children)
            lines = item_content.split("\n")
            first_line = marker + lines[0]
            rest_lines = "".join("\n" + (indent + line if line else "") for line in lines[1:])
            chunks.append(first_line + rest_lines)
        return "\n\n".join(chunks)

    def block(self, node, alternate=False):
        tag = node.tag
        if tag == "p":
            text = self.inline(node.children)
            return self.escape_block_start(text)
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            return "#" * int(tag[1]) + " " + self.inline(node.children)
        if tag == "hr":
            return "---"
        if tag == "pre":
            return self.code_block(node)
        if tag == "blockquote":
            content = self.blocks(node.children)
            lines = content.split("\n")
            return "\n".join("> " + line if line else ">" for line in lines)
        if tag in {"ul", "ol"}:
            return self.list_block(node, alternate=alternate)
        if tag == "table":
            return self.table_block(node)
        return self.blocks(node.children)

    def blocks(self, children):
        chunks = []
        pending_inline = []
        previous_list = None

        def flush():
            nonlocal previous_list
            if pending_inline:
                text = self.inline(pending_inline)
                if text:
                    text = self.escape_block_start(text)
                    chunks.append(text)
                    previous_list = None
                pending_inline.clear()

        def process(nodes):
            nonlocal previous_list
            for node in nodes:
                if isinstance(node, str) or (isinstance(node, Node) and node.tag in INLINE):
                    pending_inline.append(node)
                    continue
                if isinstance(node, Node) and node.tag in IGNORED:
                    continue
                flush()
                tag = node.tag
                if tag in WRAPPERS:
                    process(node.children)
                elif tag in BLOCKS:
                    alternate = previous_list == (tag, False)
                    value = self.block(node, alternate=alternate)
                    previous_list = (tag, alternate) if tag in {"ul", "ol"} else None
                    if value:
                        chunks.append(value)
                else:
                    process(node.children)

        process(children)
        flush()
        return "\n\n".join(chunks)

    def render(self, html):
        root = parse_fragment(html)
        markdown = self.blocks(root.children)
        return markdown + "\n" if markdown else ""

def convert(html, base_url="https://docs.example.test/"):
    return Renderer(base_url).render(html)
