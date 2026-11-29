"""HTML-to-Markdown converter for documentation migration."""
from __future__ import annotations

import re
import string
from urllib.parse import quote, urljoin

from htmltree import Node, parse_fragment, text_content

IGNORED = {"script", "style", "template"}
WRAPPERS = {"div", "section", "article"}
BLOCKS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote",
          "ul", "ol", "li", "pre", "hr", "table", "div", "section", "article"}

URL_SAFE = set(";/?:@&=+$,-_.!~*'()#ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789")
HEXDIGITS = set(string.hexdigits)


def normalize_url(base_url: str, target: str) -> str:
    """Resolve target against base_url and percent-encode unsafe characters."""
    joined = urljoin(base_url, target)
    result = []
    i = 0
    n = len(joined)
    while i < n:
        c = joined[i]
        # Keep existing valid %XX percent escapes
        if c == '%' and i + 2 < n and joined[i + 1] in HEXDIGITS and joined[i + 2] in HEXDIGITS:
            result.append(joined[i:i + 3])
            i += 3
        elif c in URL_SAFE:
            result.append(c)
            i += 1
        else:
            result.append(quote(c, safe=''))
            i += 1
    return "".join(result)


def escape_literal_text(text: str, in_table: bool = False) -> str:
    """Escape characters in text so they cannot be parsed as Markdown syntax or raw HTML."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c in {'\\', '*', '_', '~', '`', '[', ']', '<', '>', '&', '#', '!', '>', '-', '+'}:
            out.append('\\' + c)
            i += 1
        elif in_table and c == '|':
            out.append('\\' + c)
            i += 1
        elif c in {'.', ')'} and i > 0 and text[i - 1].isdigit():
            out.append('\\' + c)
            i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def escape_alt_text(text: str) -> str:
    """Escape brackets and backslashes in image alt text."""
    out = []
    for c in text:
        if c in {'\\', '[', ']'}:
            out.append('\\' + c)
        else:
            out.append(c)
    return "".join(out)


class Renderer:
    def __init__(self, base_url: str = "https://docs.example.test/"):
        self.base_url = base_url

    def destination(self, target: str, in_table: bool = False) -> str:
        dest = normalize_url(self.base_url, target)
        if in_table:
            dest = dest.replace("|", "%7C")
        return "<" + dest + ">"

    def title(self, value: str | None, in_table: bool = False) -> str:
        if value is None:
            return ""
        val = value.replace("\\", "\\\\").replace('"', '\\"')
        if in_table:
            val = val.replace("|", "\\|")
        return ' "' + val + '"'

    def code_span(self, content: str, in_table: bool = False) -> str:
        runs = set(len(m.group(0)) for m in re.finditer(r"`+", content))
        fence_len = 1
        while fence_len in runs:
            fence_len += 1
        fence = "`" * fence_len

        val = content
        if in_table:
            val = val.replace("|", "\\|")

        needs_pad = (
            val.startswith("`") or val.endswith("`")
            or (val.startswith(" ") and val.endswith(" ") and val.strip(" ") != "")
        )
        if needs_pad:
            return fence + " " + val + " " + fence
        return fence + val + fence

    def inline(self, children: list[Node | str], in_table: bool = False) -> str:
        state = {"space": True}
        active_styles: set[str] = set()

        def wrap_spaces(content: str, opening: str, closing: str) -> str:
            core = content.strip(" ")
            if not core:
                return content
            return (
                (" " if content.startswith(" ") else "")
                + opening + core + closing
                + (" " if content.endswith(" ") else "")
            )

        def render(node: Node | str) -> str:
            if isinstance(node, str):
                text = re.sub(r"\s+", " ", node)
                if state["space"]:
                    text = text.lstrip(" ")
                if text:
                    state["space"] = text.endswith(" ")
                return escape_literal_text(text, in_table=in_table)

            tag = node.tag
            if tag in IGNORED:
                return ""
            if tag == "span":
                return render_children(node.children)
            if tag == "code":
                state["space"] = False
                return self.code_span(text_content(node), in_table=in_table)
            if tag == "br":
                state["space"] = True
                return "\\\n"
            if tag == "img":
                state["space"] = False
                alt = escape_alt_text(node.attrs.get("alt", ""))
                return (
                    "![" + alt + "]("
                    + self.destination(node.attrs.get("src", ""), in_table=in_table)
                    + self.title(node.attrs.get("title"), in_table=in_table) + ")"
                )

            style_map = {
                "strong": "strong", "b": "strong",
                "em": "em", "i": "em",
                "del": "del", "s": "del",
            }
            style = style_map.get(tag)
            repeated_style = style is not None and style in active_styles
            if style is not None:
                active_styles.add(style)

            content = render_children(node.children)

            if style is not None and not repeated_style:
                active_styles.remove(style)

            if repeated_style:
                return content

            if tag in {"strong", "b"}:
                return wrap_spaces(content, "**", "**")
            if tag in {"em", "i"}:
                return wrap_spaces(content, "*", "*")
            if tag in {"del", "s"}:
                return wrap_spaces(content, "~~", "~~")
            if tag == "a":
                closing = (
                    "](" + self.destination(node.attrs.get("href", ""), in_table=in_table)
                    + self.title(node.attrs.get("title"), in_table=in_table) + ")"
                )
                return wrap_spaces(content, "[", closing)

            return content

        def render_children(nodes: list[Node | str]) -> str:
            state["space"] = True
            pieces = []
            for child in nodes:
                rendered = render(child)
                if isinstance(child, Node) and child.tag == "br" and pieces:
                    pieces[-1] = pieces[-1].rstrip(" ")
                pieces.append(rendered)
            return "".join(pieces)

        result = render_children(children).strip(" ")
        return result

    def blocks(self, children: list[Node | str]) -> str:
        chunks: list[str] = []
        inline_nodes: list[Node | str] = []
        list_counts = {"ul": 0, "ol": 0}
        last_list_tag = None

        def flatten(nodes: list[Node | str]) -> list[Node | str]:
            flat = []
            for node in nodes:
                if isinstance(node, Node) and node.tag in WRAPPERS:
                    flat.extend(flatten(node.children))
                else:
                    flat.append(node)
            return flat

        def flush():
            nonlocal last_list_tag
            if inline_nodes:
                val = self.inline(inline_nodes)
                if val:
                    chunks.append(val)
                    last_list_tag = None
                inline_nodes.clear()

        for child in flatten(children):
            if isinstance(child, Node) and child.tag in IGNORED:
                continue
            if isinstance(child, Node) and child.tag in BLOCKS:
                flush()
                tag = child.tag
                alternate_index = 0
                if tag in {"ul", "ol"}:
                    if last_list_tag == tag:
                        list_counts[tag] += 1
                    else:
                        list_counts[tag] = 0
                    alternate_index = list_counts[tag]
                    last_list_tag = tag
                else:
                    last_list_tag = None

                val = self.block(child, alternate_index=alternate_index)
                if val:
                    chunks.append(val)
            else:
                inline_nodes.append(child)
        flush()
        return "\n\n".join(chunks)

    def code_block(self, node: Node) -> str:
        code_child = next(
            (child for child in node.children
             if isinstance(child, Node) and child.tag == "code"), None
        )
        content = text_content(node)
        content = content.replace("\r\n", "\n")
        if not content.endswith("\n"):
            content += "\n"
        classes = (
            code_child.attrs.get("class", "") if code_child is not None
            else node.attrs.get("class", "")
        )
        language = next(
            (part[len("language-"):] for part in classes.split()
             if part.startswith("language-")), ""
        )
        runs = set(len(m.group(0)) for m in re.finditer(r"`+", content))
        fence_len = 3
        while fence_len in runs:
            fence_len += 1
        fence = "`" * fence_len
        return fence + language + "\n" + content + fence

    def list_block(self, node: Node, alternate_index: int = 0) -> str:
        ordered = node.tag == "ol"
        start = int(node.attrs.get("start", "1")) if ordered else 1
        chunks = []
        items = [child for child in node.children
                 if isinstance(child, Node) and child.tag == "li"]

        bullet_markers = ["- ", "+ ", "* "]
        ordered_styles = [". ", ") "]

        for offset, child in enumerate(items):
            if ordered:
                delim = ordered_styles[alternate_index % len(ordered_styles)]
                marker = f"{start + offset}{delim}"
            else:
                marker = bullet_markers[alternate_index % len(bullet_markers)]

            content = self.blocks(child.children)
            lines = content.split("\n")
            indentation = " " * len(marker)
            item_str = (
                marker + lines[0]
                + "".join("\n" + (indentation + line if line else "") for line in lines[1:])
            )
            chunks.append(item_str)
        return "\n\n".join(chunks)

    def table_block(self, node: Node) -> str:
        rows = []

        def collect(parent):
            for child in parent.children:
                if not isinstance(child, Node):
                    continue
                if child.tag == "tr":
                    rows.append([
                        cell for cell in child.children
                        if isinstance(cell, Node) and cell.tag in {"th", "td"}
                    ])
                elif child.tag not in IGNORED:
                    collect(child)

        collect(node)
        if not rows:
            return ""

        header_cells = rows[0]
        align_map = {
            "left": ":---",
            "right": "---:",
            "center": ":---:",
        }
        delimiters = [
            align_map.get(cell.attrs.get("align", "").lower(), "---")
            for cell in header_cells
        ]

        output = []
        # Header row
        output.append("| " + " | ".join(self.inline(cell.children, in_table=True) for cell in rows[0]) + " |")
        # Delimiter row
        output.append("| " + " | ".join(delimiters) + " |")
        # Body rows
        for row in rows[1:]:
            output.append("| " + " | ".join(self.inline(cell.children, in_table=True) for cell in row) + " |")

        return "\n".join(output)

    def block(self, node: Node, alternate_index: int = 0) -> str:
        tag = node.tag
        if tag == "p":
            return self.inline(node.children)
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            return "#" * int(tag[1]) + " " + self.inline(node.children)
        if tag == "hr":
            return "---"
        if tag == "pre":
            return self.code_block(node)
        if tag == "blockquote":
            content = self.blocks(node.children)
            return "\n".join("> " + line if line else ">" for line in content.split("\n"))
        if tag in {"ul", "ol"}:
            return self.list_block(node, alternate_index=alternate_index)
        if tag == "table":
            return self.table_block(node)
        return self.blocks(node.children)

    def render(self, html: str) -> str:
        markdown = self.blocks(parse_fragment(html).children)
        return markdown + "\n" if markdown else ""


def convert(html: str, base_url: str = "https://docs.example.test/") -> str:
    return Renderer(base_url).render(html)
