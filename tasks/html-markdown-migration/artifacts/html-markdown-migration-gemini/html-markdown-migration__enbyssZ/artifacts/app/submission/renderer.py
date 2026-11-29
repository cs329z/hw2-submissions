import re
from urllib.parse import urlsplit, urljoin
from htmltree import Node, parse_fragment, text_content

DROP = {"script", "style", "template"}
WRAPPERS = {"div", "section", "article"}
INLINE_TAGS = {"span", "strong", "b", "em", "i", "del", "s", "code", "br", "a", "img"}
BLOCK_TAGS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "ul", "ol", "pre", "hr", "table"}

ESCAPABLE = set(r'\`*_{}[]<>()#+-.!|~')

def escape_text(text, in_table=False):
    out = []
    for ch in text:
        if ch in ESCAPABLE:
            out.append('\\' + ch)
        else:
            out.append(ch)
    return ''.join(out)

def escape_alt(text, in_table=False):
    out = []
    for ch in text:
        if ch in {'\\', '[', ']'} or (in_table and ch == '|'):
            out.append('\\' + ch)
        else:
            out.append(ch)
    return ''.join(out)

def escape_title(title, in_table=False):
    if not title:
        return ""
    out = []
    for ch in title:
        if ch in {'\\', '"'}:
            out.append('\\' + ch)
        elif in_table and ch == '|':
            out.append('\\|')
        else:
            out.append(ch)
    return ' "' + ''.join(out) + '"'

def normalize_destination_spec(base, target):
    value = urljoin(base, target)
    scheme = re.match(r'[A-Za-z][A-Za-z0-9+.-]*:', value)
    if scheme:
        value = scheme.group().lower() + value[scheme.end():]
    parts = urlsplit(value)
    if parts.netloc:
        userinfo, separator, hostport = parts.netloc.rpartition('@')
        prefix = userinfo + separator if separator else ''
        if not separator:
            hostport = parts.netloc
        upper = hostport.upper()
        if upper.startswith('%5B') and '%5D' in upper:
            end = upper.index('%5D') + 3
            host, port = hostport[:end], hostport[end:]
            zone = host.upper().find('%25')
            host = host.lower() if zone < 0 else host[:zone].lower() + host[zone:]
        else:
            host, separator, port = hostport.partition(':')
            host = host.lower()
            port = separator + port if separator else ''
        authority = prefix + host + port
        start = len(parts.scheme) + 3 if parts.scheme else 2
        value = value[:start] + authority + value[start + len(parts.netloc):]

    ENCODE_CHARS = {
        0x20: '%20', 0x22: '%22', 0x3C: '%3C', 0x3E: '%3E',
        0x5B: '%5B', 0x5C: '%5C', 0x5D: '%5D', 0x5E: '%5E',
        0x60: '%60', 0x7B: '%7B', 0x7C: '%7C', 0x7D: '%7D',
        0x7F: '%7F'
    }
    for i in range(32):
        ENCODE_CHARS[i] = f'%{i:02X}'

    out = []
    l = len(value)
    i = 0
    hexdigits = set('0123456789abcdefABCDEF')
    while i < l:
        code = ord(value[i])
        if code == 0x25 and i + 2 < l and value[i+1] in hexdigits and value[i+2] in hexdigits:
            out.append(value[i:i+3])
            i += 3
            continue
        if code == 0x25:
            out.append('%25')
            i += 1
            continue
        if code in ENCODE_CHARS:
            out.append(ENCODE_CHARS[code])
            i += 1
            continue
        if code < 128:
            out.append(value[i])
            i += 1
            continue
        b = value[i].encode('utf-8')
        for byte in b:
            out.append(f'%{byte:02X}')
        i += 1
    encoded = ''.join(out)
    return re.sub(r'%[0-9A-Fa-f]{2}', lambda match: match.group().upper(), encoded)

def format_destination(dest):
    res = []
    depth = 0
    for ch in dest:
        if ch == '(':
            depth += 1
            res.append(ch)
        elif ch == ')':
            if depth > 0:
                depth -= 1
                res.append(ch)
            else:
                res.append('\\)')
        else:
            res.append(ch)
    if depth > 0:
        return dest.replace('(', '\\(').replace(')', '\\)')
    return ''.join(res)

def code_span(content, in_table=False):
    runs = set(len(m.group(0)) for m in re.finditer(r'`+', content))
    fence_len = 1
    while fence_len in runs:
        fence_len += 1
    fence = '`' * fence_len
    pad = content.startswith('`') or content.endswith('`') or (content.startswith(' ') and content.endswith(' ') and content.strip(' ') != '')
    inner = content
    if in_table:
        inner = inner.replace('|', '\\|')
    space = ' ' if pad else ''
    return fence + space + inner + space + fence

STYLE_MAP = {'strong': 'strong', 'b': 'strong', 'em': 'em', 'i': 'em', 'del': 'del', 's': 'del'}

def collect_inlines(nodes, base_url, styles=(), link=None):
    atoms = []
    for node in nodes:
        if isinstance(node, str):
            atoms.append({'type': 'text', 'text': node, 'styles': set(styles), 'link': link})
        elif node.tag in DROP:
            continue
        elif node.tag in STYLE_MAP:
            s = STYLE_MAP[node.tag]
            atoms.extend(collect_inlines(node.children, base_url, styles + (s,), link))
        elif node.tag == 'span':
            atoms.extend(collect_inlines(node.children, base_url, styles, link))
        elif node.tag == 'a':
            target = {
                'destination': normalize_destination_spec(base_url, node.attrs.get('href', '')),
                'title': node.attrs.get('title')
            }
            atoms.extend(collect_inlines(node.children, base_url, styles, target))
        elif node.tag == 'img':
            target = {
                'destination': normalize_destination_spec(base_url, node.attrs.get('src', '')),
                'alt': node.attrs.get('alt', ''),
                'title': node.attrs.get('title')
            }
            atoms.append({'type': 'img', 'image': target, 'styles': set(styles), 'link': link})
        elif node.tag == 'code':
            atoms.append({'type': 'code', 'text': text_content(node), 'styles': set(styles), 'link': link})
        elif node.tag == 'br':
            atoms.append({'type': 'br'})
    return atoms

def render_tokens(atoms, in_table=False):
    tokens = []
    pending_space = False

    for atom in atoms:
        if atom['type'] == 'text':
            for part in re.findall(r'\s+|\S+', atom['text']):
                if part.isspace():
                    pending_space = True
                    continue
                if pending_space and tokens and tokens[-1]['type'] != 'br':
                    tokens.append({'type': 'space'})
                pending_space = False
                tokens.append({'type': 'word', 'text': part, 'styles': atom['styles'], 'link': atom['link']})
        elif atom['type'] == 'br':
            pending_space = False
            tokens.append({'type': 'br'})
        elif atom['type'] == 'code':
            if pending_space and tokens and tokens[-1]['type'] != 'br':
                tokens.append({'type': 'space'})
            pending_space = False
            tokens.append({'type': 'code', 'text': atom['text'], 'styles': atom['styles'], 'link': atom['link']})
        elif atom['type'] == 'img':
            if pending_space and tokens and tokens[-1]['type'] != 'br':
                tokens.append({'type': 'space'})
            pending_space = False
            tokens.append({'type': 'img', 'image': atom['image'], 'styles': atom['styles'], 'link': atom['link']})

    groups = []
    for tok in tokens:
        if tok['type'] in {'space', 'br'}:
            groups.append(tok)
            continue
        link = tok.get('link')
        styles = tuple(sorted(tok.get('styles', set())))
        key = (link, styles)
        if groups and groups[-1]['type'] == 'group' and groups[-1]['key'] == key:
            groups[-1]['items'].append(tok)
        else:
            groups.append({'type': 'group', 'key': key, 'link': link, 'styles': set(styles), 'items': [tok]})

    out = []
    for grp in groups:
        if grp['type'] == 'space':
            out.append(' ')
            continue
        if grp['type'] == 'br':
            out.append('  \n')
            continue

        item_strs = []
        for it in grp['items']:
            if it['type'] == 'code':
                item_strs.append(code_span(it['text'], in_table=in_table))
            elif it['type'] == 'img':
                img = it['image']
                dest = format_destination(img['destination'])
                title = escape_title(img['title'], in_table=in_table)
                alt = escape_alt(img['alt'], in_table=in_table)
                item_strs.append(f"![{alt}]({dest}{title})")
            else:
                item_strs.append(escape_text(it['text'], in_table=in_table))

        inner = ''.join(item_strs)
        styles = grp['styles']
        if 'del' in styles:
            inner = f"~~{inner}~~"
        has_strong = 'strong' in styles
        has_em = 'em' in styles
        if has_strong and has_em:
            inner = f"***{inner}***"
        elif has_strong:
            inner = f"**{inner}**"
        elif has_em:
            inner = f"*_{inner}_*" if inner.startswith('*') else f"*{inner}*"

        link = grp['link']
        if link is not None:
            dest = format_destination(link['destination'])
            title = escape_title(link['title'], in_table=in_table)
            inner = f"[{inner}]({dest}{title})"

        out.append(inner)

    res = ''.join(out)
    res = re.sub(r' +  \n', '  \n', res)
    res = re.sub(r'  \n +', '  \n', res)
    return res

class Converter:
    def __init__(self, base_url="https://docs.example.test/"):
        self.base_url = base_url

    def render_inline(self, nodes, in_table=False):
        atoms = collect_inlines(nodes, self.base_url)
        return render_tokens(atoms, in_table=in_table)

    def extract_blocks(self, nodes):
        blocks = []
        pending = []

        def flush():
            if pending:
                # Check if pending has visible inline content
                atoms = collect_inlines(pending, self.base_url)
                nodes_to_save = list(pending)
                pending.clear()
                for atom in atoms:
                    if atom['type'] != 'text' or atom['text'].strip():
                        blocks.append(Node('p', children=nodes_to_save))
                        break

        for node in nodes:
            if isinstance(node, str) or (isinstance(node, Node) and node.tag in INLINE_TAGS):
                pending.append(node)
                continue
            if isinstance(node, Node) and node.tag in DROP:
                continue
            flush()
            tag = node.tag
            if tag in WRAPPERS:
                blocks.extend(self.extract_blocks(node.children))
            elif tag in BLOCK_TAGS:
                blocks.append(node)
        flush()
        return blocks

    def convert_code_block(self, node):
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
        runs = [len(m.group(0)) for m in re.finditer(r'`+', content)]
        fence_len = max(max(runs, default=0) + 1, 3)
        fence = '`' * fence_len
        return f"{fence}{language}\n{content}{fence}"

    def convert_table(self, node):
        rows = []
        def collect(children):
            for child in children:
                if isinstance(child, str) or child.tag in DROP:
                    continue
                if child.tag == 'tr':
                    rows.append(child)
                elif child.tag in {'thead', 'tbody', 'tfoot'}:
                    collect(child.children)
        collect(node.children)
        if not rows:
            return ""

        cells = [[cell for cell in row.children if isinstance(cell, Node) and cell.tag in {'th', 'td'}]
                 for row in rows]
        if not cells or not cells[0]:
            return ""

        header_cells = cells[0]
        align_attrs = [cell.attrs.get('align', '').lower() for cell in header_cells]

        def align_delim(align):
            if align == 'left':
                return ':---'
            elif align == 'right':
                return '---:'
            elif align == 'center':
                return ':---:'
            return '---'

        delims = [align_delim(a) for a in align_attrs]

        lines = []
        header_rendered = [self.render_inline(cell.children, in_table=True) for cell in header_cells]
        lines.append('| ' + ' | '.join(header_rendered) + ' |')
        lines.append('| ' + ' | '.join(delims) + ' |')

        for row in cells[1:]:
            row_rendered = [self.render_inline(cell.children, in_table=True) for cell in row]
            lines.append('| ' + ' | '.join(row_rendered) + ' |')

        return '\n'.join(lines)

    def convert_list(self, node, depth=0, list_toggle=False):
        ordered = node.tag == 'ol'
        start = int(node.attrs.get('start', '1')) if ordered else 1

        items = [child for child in node.children
                 if isinstance(child, Node) and child.tag == 'li']

        item_chunks = []
        for offset, li in enumerate(items):
            if ordered:
                num = start + offset
                marker = f"{num}) " if list_toggle else f"{num}. "
            else:
                marker = "+ " if list_toggle else "- "

            indent = " " * len(marker)
            sub_blocks = self.convert_blocks(li.children, depth=depth + 1)
            lines = sub_blocks.split('\n')

            first_line = marker + (lines[0] if lines else "")
            rest_lines = [indent + l if l else "" for l in lines[1:]]
            chunk = '\n'.join([first_line] + rest_lines)
            item_chunks.append(chunk)

        return '\n\n'.join(item_chunks)

    def convert_block(self, node, depth=0, list_toggle=False):
        tag = node.tag
        if tag == 'p':
            return self.render_inline(node.children)
        if tag in {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}:
            level = int(tag[1])
            return '#' * level + ' ' + self.render_inline(node.children)
        if tag == 'hr':
            return '---'
        if tag == 'pre':
            return self.convert_code_block(node)
        if tag == 'blockquote':
            content = self.convert_blocks(node.children, depth=depth)
            return '\n'.join('> ' + line if line else '>' for line in content.split('\n'))
        if tag in {'ul', 'ol'}:
            return self.convert_list(node, depth=depth, list_toggle=list_toggle)
        if tag == 'table':
            return self.convert_table(node)
        return ""

    def convert_blocks(self, nodes, depth=0):
        blocks = self.extract_blocks(nodes)
        chunks = []
        prev_tag = None
        list_toggle = False
        for block in blocks:
            if block.tag in {'ul', 'ol'} and prev_tag == block.tag:
                list_toggle = not list_toggle
            elif block.tag in {'ul', 'ol'}:
                list_toggle = False

            val = self.convert_block(block, depth=depth, list_toggle=list_toggle)
            if val:
                chunks.append(val)
                prev_tag = block.tag
            else:
                prev_tag = None
        return '\n\n'.join(chunks)

    def convert(self, html):
        tree = parse_fragment(html)
        md = self.convert_blocks(tree.children)
        return md + '\n' if md else ""

def convert(html, base_url="https://docs.example.test/"):
    return Converter(base_url).convert(html)
