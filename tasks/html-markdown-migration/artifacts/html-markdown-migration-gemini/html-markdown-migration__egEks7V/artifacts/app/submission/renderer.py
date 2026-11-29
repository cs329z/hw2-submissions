"""Documentation migration HTML-to-Markdown converter."""
import re
import string
from urllib.parse import urljoin

from htmltree import Node, parse_fragment, text_content

IGNORED = {"script", "style", "template"}
BLOCKS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote",
          "ul", "ol", "li", "pre", "hr", "table", "div", "section", "article"}
PUNCTUATION = set(string.punctuation)

class Renderer:
    def __init__(self, base_url="https://docs.example.test/"):
        self.base_url = base_url

    def escape_text(self, text, table=False):
        chars = ['\\', '*', '_', '~', '[', ']', '<', '>', '`', '#', '&', '!', '|', '-', '+', '.', ')', '(', ':', '=']
        for c in chars:
            text = text.replace(c, '\\' + c)
        return text

    def destination(self, target, table=False):
        target = urljoin(self.base_url, target)
        target = target.replace("\\", "\\\\").replace("<", "\\<").replace(">", "\\>")
        if table:
            target = target.replace("|", "\\|")
        return "<" + target + ">"

    def title(self, value, table=False):
        if value is None:
            return ""
        value = value.replace("\\", "\\\\").replace('"', '\\"')
        if table:
            value = value.replace("|", "\\|")
        return ' "' + value + '"'

    def code_span(self, content, table=False):
        runs = [len(run) for run in re.findall(r"`+", content)]
        k = 1
        while k in runs:
            k += 1
        fence = "`" * k
        if table:
            content = content.replace("|", "\\|")
        if content and not content.strip(" "):
            return fence + content + fence
        else:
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
                text = re.sub(r"\s+", " ", node)
                if state["space"]:
                    text = text.lstrip(" ")
                if text:
                    state["space"] = text.endswith(" ")
                return self.escape_text(text, table)
            tag = node.tag
            if tag in IGNORED:
                return ""
            if tag == "code":
                state["space"] = False
                return self.code_span(text_content(node), table)
            if tag == "br":
                state["space"] = True
                return "\\\n"
            if tag == "img":
                state["space"] = False
                alt = self.escape_text(node.attrs.get("alt", ""), table)
                return (
                    "![" + alt + "](" + self.destination(node.attrs.get("src", ""), table)
                    + self.title(node.attrs.get("title"), table) + ")"
                )
            if tag == "span":
                return render_children(node.children)
            style = {"strong": "strong", "b": "strong", "em": "em",
                     "i": "em", "del": "del", "s": "del"}.get(tag)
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
                    "](" + self.destination(node.attrs.get("href", ""), table)
                    + self.title(node.attrs.get("title"), table) + ")"
                )
                return wrap_spaces(content, "[", closing)
            return content

        def render_children(nodes):
            pieces = []
            for child in nodes:
                rendered = render(child)
                if isinstance(child, Node) and child.tag == "br" and pieces:
                    pieces[-1] = pieces[-1].rstrip(" ")
                pieces.append(rendered)
            return "".join(pieces)

        return render_children(children).strip(" ")

    def blocks(self, children):
        chunks, inline_nodes = [], []
        previous_list = None

        def flatten(nodes, nested=False):
            for node in nodes:
                if isinstance(node, Node) and node.tag in {"div", "section", "article"}:
                    pending = []
                    for inner in flatten(node.children, nested=True):
                        if isinstance(inner, Node) and inner.tag in BLOCKS:
                            if self.inline(pending):
                                if nested:
                                    yield from pending
                                else:
                                    yield Node("p", children=list(pending))
                            pending.clear()
                            yield inner
                        else:
                            pending.append(inner)
                    if self.inline(pending):
                        if nested:
                            yield from pending
                        else:
                            yield Node("p", children=list(pending))
                else:
                    yield node

        def flush():
            nonlocal previous_list
            if inline_nodes:
                value = self.inline(inline_nodes)
                if value:
                    chunks.append(value)
                    previous_list = None
                inline_nodes.clear()

        for child in flatten(children):
            if isinstance(child, Node) and child.tag in IGNORED:
                continue
            if isinstance(child, Node) and child.tag in BLOCKS:
                flush()
                alternate = previous_list == (child.tag, False)
                value = self.block(child, alternate=alternate)
                previous_list = (
                    (child.tag, alternate) if child.tag in {"ul", "ol"} else None
                )
                if value:
                    chunks.append(value)
            else:
                inline_nodes.append(child)
        flush()
        return "\n\n".join(chunks)

    def code_block(self, node):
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
        runs = [len(run) for run in re.findall(r"~+", content)]
        fence = "~" * max(3, max(runs, default=0) + 1)
        return fence + language + "\n" + content + fence

    def list_block(self, node, alternate=False):
        ordered = node.tag == "ol"
        start = int(node.attrs.get("start", "1")) if ordered else 1
        chunks = []
        items = [child for child in node.children
                 if isinstance(child, Node) and child.tag == "li"]
        for offset, child in enumerate(items):
            marker = (f"{start + offset}" + (") " if alternate else ". ")) if ordered else ("+ " if alternate else "- ")
            indentation = " " * len(marker)
            content = self.blocks(child.children)
            lines = content.split("\n")
            if lines:
                first_line = marker + lines[0]
                rest_lines = [
                    (indentation + line) if line else ""
                    for line in lines[1:]
                ]
                chunks.append(first_line + "".join("\n" + r for r in rest_lines))
        return "\n\n".join(chunks)

    def table_block(self, node):
        rows = []

        def collect(parent):
            for child in parent.children:
                if not isinstance(child, Node) or child.tag in IGNORED:
                    continue
                if child.tag == "tr":
                    rows.append([
                        cell for cell in child.children
                        if isinstance(cell, Node) and cell.tag in {"th", "td"}
                    ])
                elif child.tag in {"thead", "tbody", "tfoot"}:
                    collect(child)
        collect(node)
        if not rows:
            return ""
        alignments = {
            "left": ":---", "right": "---:", "center": ":---:"
        }
        align_row = [
            alignments.get(cell.attrs.get("align", "").lower(), "---")
            for cell in rows[0]
        ]
        output = []
        for index, row in enumerate(rows):
            output.append(
                "| " + " | ".join(self.inline(cell.children, table=True)
                                  for cell in row) + " |"
            )
            if index == 0:
                output.append(
                    "| " + " | ".join(align_row) + " |"
                )
        return "\n".join(output)

    def block(self, node, alternate=False):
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
            return self.list_block(node, alternate=alternate)
        if tag == "table":
            return self.table_block(node)
        return self.blocks(node.children)

    def render(self, html):
        markdown = self.blocks(parse_fragment(html).children)
        return markdown + "\n" if markdown else ""

def convert(html, base_url="https://docs.example.test/"):
    return Renderer(base_url).render(html)
