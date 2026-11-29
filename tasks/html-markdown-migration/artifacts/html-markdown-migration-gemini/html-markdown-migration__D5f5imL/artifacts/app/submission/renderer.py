"""HTML-to-Markdown renderer adhering to the documentation migration contract."""
from __future__ import annotations

import re
import string
from urllib.parse import quote, urljoin

from htmltree import Node, parse_fragment

VOID = {"br", "img", "hr"}
DROP = {"script", "style", "template"}
WRAPPERS = {"div", "section", "article"}
INLINE = {"span", "strong", "b", "em", "i", "del", "s", "code", "br", "a", "img"}
BLOCKS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "ul", "ol", "pre", "hr", "table"}
STYLE_TAGS = {"strong": "strong", "b": "strong", "em": "em", "i": "em", "del": "del", "s": "del"}

ENCODE_DEFAULT_CHARS = ";/?:@&=+$,-_.!~*'()#"
URL_ALLOWED_CHARS = set(ENCODE_DEFAULT_CHARS + string.ascii_letters + string.digits)
HEX_DIGITS = set(string.hexdigits)


def encode_url(url: str) -> str:
    """Encode destination URLs matching markdown-it normalizeLink."""
    result = []
    i = 0
    l = len(url)
    while i < l:
        c = url[i]
        if c == "%" and i + 2 < l and url[i + 1] in HEX_DIGITS and url[i + 2] in HEX_DIGITS:
            result.append(url[i:i + 3])
            i += 3
            continue
        if c in URL_ALLOWED_CHARS:
            result.append(c)
            i += 1
            continue
        result.append(quote(c))
        i += 1
    return "".join(result)


def escape_punctuation(text: str) -> str:
    """Backslash-escape all ASCII punctuation characters."""
    out = []
    for c in text:
        if c in string.punctuation:
            out.append("\\" + c)
        else:
            out.append(c)
    return "".join(out)


def extract_literal(nodes: list[Node | str]) -> str:
    """Extract raw text recursively, omitting dropped elements."""
    parts = []
    for node in nodes:
        if isinstance(node, str):
            parts.append(node)
        elif node.tag not in DROP:
            parts.append(extract_literal(node.children))
    return "".join(parts)


def format_code_span(text: str, in_table: bool = False) -> str:
    """Format an inline code span with backticks and padding."""
    if in_table:
        text = text.replace("|", "\\|")
    runs = set(len(m) for m in re.findall(r"`+", text))
    fence_len = 1
    while fence_len in runs:
        fence_len += 1
    fence = "`" * fence_len

    if not text.strip(" "):
        return f"{fence}{text}{fence}"
    if text.startswith("`") or text.endswith("`") or text.startswith(" ") or text.endswith(" "):
        return f"{fence} {text} {fence}"
    return f"{fence}{text}{fence}"


class InlineRenderer:
    def __init__(self, base_url: str, in_table: bool = False):
        self.base_url = base_url
        self.in_table = in_table

    def normalize_destination(self, target: str) -> str:
        joined = urljoin(self.base_url, target)
        return encode_url(joined)

    def render_inline(self, nodes: list[Node | str]) -> str:
        atoms = self._collect_atoms(nodes, active_styles=(), current_link=None)
        return self._render_atoms(atoms)

    def _collect_atoms(
        self,
        nodes: list[Node | str],
        active_styles: tuple[str, ...],
        current_link: dict[str, str | None] | None,
    ) -> list[dict]:
        atoms = []
        for node in nodes:
            if isinstance(node, str):
                atoms.append({
                    "type": "text",
                    "text": node,
                    "styles": active_styles,
                    "link": current_link,
                })
            elif node.tag in DROP:
                continue
            elif node.tag in STYLE_TAGS:
                style = STYLE_TAGS[node.tag]
                new_styles = active_styles if style in active_styles else active_styles + (style,)
                atoms.extend(self._collect_atoms(node.children, new_styles, current_link))
            elif node.tag == "span":
                atoms.extend(self._collect_atoms(node.children, active_styles, current_link))
            elif node.tag == "a":
                link_info = {
                    "destination": self.normalize_destination(node.attrs.get("href", "")),
                    "title": node.attrs.get("title"),
                }
                atoms.extend(self._collect_atoms(node.children, active_styles, link_info))
            elif node.tag == "img":
                atoms.append({
                    "type": "image",
                    "destination": self.normalize_destination(node.attrs.get("src", "")),
                    "alt": node.attrs.get("alt", ""),
                    "title": node.attrs.get("title"),
                    "styles": active_styles,
                    "link": current_link,
                })
            elif node.tag == "code":
                atoms.append({
                    "type": "code",
                    "text": extract_literal(node.children),
                    "styles": active_styles,
                    "link": current_link,
                })
            elif node.tag == "br":
                atoms.append({"type": "break"})
        return atoms

    def _render_atoms(self, atoms: list[dict]) -> str:
        # Tokenize into text words, code, images, breaks, and spaces
        tokens = []
        pending_space = False

        for atom in atoms:
            atom_type = atom["type"]
            if atom_type == "text":
                parts = re.findall(r"\s+|\S+", atom["text"])
                for part in parts:
                    if part.isspace():
                        pending_space = True
                    else:
                        if pending_space and tokens and tokens[-1]["type"] != "break":
                            tokens.append({"type": "space"})
                        pending_space = False
                        tokens.append({
                            "type": "text",
                            "text": part,
                            "styles": atom["styles"],
                            "link": atom["link"],
                        })
            elif atom_type == "break":
                pending_space = False
                tokens.append({"type": "break"})
            elif atom_type in {"code", "image"}:
                if pending_space and tokens and tokens[-1]["type"] != "break":
                    tokens.append({"type": "space"})
                pending_space = False
                tokens.append(atom)

        # Group consecutive tokens by (link)
        link_groups = []
        for token in tokens:
            if not link_groups or link_groups[-1]["link"] != token.get("link"):
                link_groups.append({
                    "link": token.get("link"),
                    "tokens": [token],
                })
            else:
                link_groups[-1]["tokens"].append(token)

        # Render each link group
        rendered_pieces = []
        for lg in link_groups:
            link_info = lg["link"]
            group_tokens = lg["tokens"]
            group_rendered = self._render_token_sequence(group_tokens)

            if link_info is not None:
                dest = link_info["destination"]
                title = link_info.get("title")
                title_str = ""
                if title is not None:
                    esc_title = title.replace("\\", "\\\\").replace('"', '\\"')
                    if self.in_table:
                        esc_title = esc_title.replace("|", "\\|")
                    title_str = f' "{esc_title}"'
                rendered_pieces.append(f"[{group_rendered}](<{dest}>{title_str})")
            else:
                rendered_pieces.append(group_rendered)

        return "".join(rendered_pieces).strip(" ")

    def _render_token_sequence(self, tokens: list[dict]) -> str:
        # Group consecutive tokens by styles
        style_groups = []
        for token in tokens:
            if token["type"] in {"space", "break"}:
                if style_groups:
                    style_groups[-1]["tokens"].append(token)
                else:
                    style_groups.append({"styles": (), "tokens": [token]})
            else:
                styles = tuple(sorted(set(token.get("styles", ()))))
                if not style_groups or style_groups[-1]["styles"] != styles:
                    style_groups.append({"styles": styles, "tokens": [token]})
                else:
                    style_groups[-1]["tokens"].append(token)

        pieces = []
        for sg in style_groups:
            styles = sg["styles"]
            sg_tokens = sg["tokens"]

            inner_parts = []
            for t in sg_tokens:
                t_type = t["type"]
                if t_type == "space":
                    inner_parts.append(" ")
                elif t_type == "break":
                    if inner_parts and inner_parts[-1] == " ":
                        inner_parts.pop()
                    inner_parts.append("\\\n")
                elif t_type == "text":
                    inner_parts.append(escape_punctuation(t["text"]))
                elif t_type == "code":
                    inner_parts.append(format_code_span(t["text"], in_table=self.in_table))
                elif t_type == "image":
                    alt = escape_punctuation(t["alt"])
                    dest = t["destination"]
                    title = t.get("title")
                    title_str = ""
                    if title is not None:
                        esc_title = title.replace("\\", "\\\\").replace('"', '\\"')
                        if self.in_table:
                            esc_title = esc_title.replace("|", "\\|")
                        title_str = f' "{esc_title}"'
                    inner_parts.append(f"![{alt}](<{dest}>{title_str})")

            inner_content = "".join(inner_parts)
            if not inner_content:
                continue

            if not styles:
                pieces.append(inner_content)
            else:
                lead_space = " " if inner_content.startswith(" ") else ""
                trail_space = " " if inner_content.endswith(" ") else ""
                core = inner_content.strip(" ")
                if not core:
                    pieces.append(inner_content)
                    continue

                open_delim = ""
                close_delim = ""
                if "em" in styles:
                    open_delim += "*"
                    close_delim = "*" + close_delim
                if "strong" in styles:
                    open_delim += "**"
                    close_delim = "**" + close_delim
                if "del" in styles:
                    open_delim += "~~"
                    close_delim = "~~" + close_delim

                pieces.append(lead_space + open_delim + core + close_delim + trail_space)

        return "".join(pieces)


class Renderer:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.prev_list_tag: str | None = None
        self.prev_list_marker_idx: int = 0

    def render_inline(self, nodes: list[Node | str], in_table: bool = False) -> str:
        return InlineRenderer(self.base_url, in_table=in_table).render_inline(nodes)

    def render_blocks(self, nodes: list[Node | str]) -> list[str]:
        blocks = []
        pending_inline: list[Node | str] = []

        def flush_inline():
            if pending_inline:
                text = self.render_inline(pending_inline)
                pending_inline.clear()
                if text:
                    blocks.append(text)
                    self.prev_list_tag = None

        for node in nodes:
            if isinstance(node, str) or (isinstance(node, Node) and node.tag in INLINE):
                pending_inline.append(node)
                continue
            if isinstance(node, Node) and node.tag in DROP:
                continue

            flush_inline()
            tag = node.tag
            if tag in WRAPPERS:
                blocks.extend(self.render_blocks(node.children))
            elif tag == "p":
                text = self.render_inline(node.children)
                if text:
                    blocks.append(text)
                    self.prev_list_tag = None
            elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
                level = int(tag[1])
                text = self.render_inline(node.children)
                blocks.append("#" * level + " " + text)
                self.prev_list_tag = None
            elif tag == "hr":
                blocks.append("---")
                self.prev_list_tag = None
            elif tag == "pre":
                blocks.append(self.render_code_block(node))
                self.prev_list_tag = None
            elif tag == "blockquote":
                inner_blocks = self.render_blocks(node.children)
                inner_text = "\n\n".join(inner_blocks)
                quoted_lines = [
                    ("> " + line if line else ">")
                    for line in inner_text.split("\n")
                ]
                blocks.append("\n".join(quoted_lines))
                self.prev_list_tag = None
            elif tag in {"ul", "ol"}:
                if self.prev_list_tag == tag:
                    marker_idx = (self.prev_list_marker_idx + 1) % (3 if tag == "ul" else 2)
                else:
                    marker_idx = 0
                self.prev_list_tag = tag
                self.prev_list_marker_idx = marker_idx
                blocks.append(self.render_list(node, marker_idx))
            elif tag == "table":
                table_md = self.render_table(node)
                if table_md:
                    blocks.append(table_md)
                self.prev_list_tag = None

        flush_inline()
        return blocks

    def render_code_block(self, node: Node) -> str:
        code_children = [c for c in node.children if isinstance(c, Node) and c.tag == "code"]
        language = ""
        if code_children:
            classes = code_children[0].attrs.get("class", "").split()
            for name in classes:
                if name.startswith("language-") and name[len("language-"):]:
                    language = name[len("language-"):]
                    break

        content = extract_literal(node.children)
        content = content.replace("\r\n", "\n")
        if not content.endswith("\n"):
            content += "\n"

        backtick_runs = [len(m) for m in re.findall(r"`+", content)]
        max_bt = max(backtick_runs) if backtick_runs else 0
        fence_len = max(3, max_bt + 1)
        fence = "`" * fence_len

        return f"{fence}{language}\n{content}{fence}"

    def render_list(self, node: Node, marker_idx: int = 0) -> str:
        ordered = node.tag == "ol"
        start_num = int(node.attrs.get("start", "1")) if ordered else 1

        items = [c for c in node.children if isinstance(c, Node) and c.tag == "li"]
        item_strings = []

        ul_markers = ["-   ", "+   ", "*   "]
        ol_delims = [".  ", ")  "]

        for idx, item in enumerate(items):
            current_num = start_num + idx
            if ordered:
                delim = ol_delims[marker_idx % len(ol_delims)]
                marker = f"{current_num}{delim}"
            else:
                marker = ul_markers[marker_idx % len(ul_markers)]
            indent = " " * len(marker)

            sub_renderer = Renderer(self.base_url)
            item_blocks = sub_renderer.render_blocks(item.children)
            if not item_blocks:
                item_content = ""
            else:
                item_content = "\n\n".join(item_blocks)

            lines = item_content.split("\n")
            indented_lines = [marker + lines[0]]
            for line in lines[1:]:
                if line:
                    indented_lines.append(indent + line)
                else:
                    indented_lines.append("")
            item_strings.append("\n".join(indented_lines))

        return "\n\n".join(item_strings)

    def render_table(self, node: Node) -> str:
        rows: list[Node] = []

        def collect_rows(parent: Node):
            for child in parent.children:
                if isinstance(child, str) or child.tag in DROP:
                    continue
                if child.tag == "tr":
                    rows.append(child)
                elif child.tag in {"thead", "tbody", "tfoot"}:
                    collect_rows(child)

        collect_rows(node)
        if not rows:
            return ""

        header_cells = [c for c in rows[0].children if isinstance(c, Node) and c.tag in {"th", "td"}]
        alignments = []
        for cell in header_cells:
            align = cell.attrs.get("align", "").lower()
            if align == "left":
                alignments.append(":---")
            elif align == "right":
                alignments.append("---:")
            elif align == "center":
                alignments.append(":---:")
            else:
                alignments.append("---")

        rendered_rows = []
        header_rendered = [self.render_inline(cell.children, in_table=True) for cell in header_cells]
        rendered_rows.append("| " + " | ".join(header_rendered) + " |")
        rendered_rows.append("| " + " | ".join(alignments) + " |")

        for row in rows[1:]:
            cells = [c for c in row.children if isinstance(c, Node) and c.tag in {"th", "td"}]
            row_rendered = [self.render_inline(cell.children, in_table=True) for cell in cells]
            rendered_rows.append("| " + " | ".join(row_rendered) + " |")

        return "\n".join(rendered_rows)

    def render(self, html: str) -> str:
        root = parse_fragment(html)
        blocks = self.render_blocks(root.children)
        markdown = "\n\n".join(blocks)
        return markdown + "\n" if markdown else ""


def convert(html: str, base_url: str = "https://docs.example.test/") -> str:
    return Renderer(base_url).render(html)
