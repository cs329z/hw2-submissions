#!/usr/bin/env python3
"""Semantic HTML-to-Markdown comparison, independent of converter code.

API: compare(html, markdown, base_url='https://docs.example.test/')
CLI: python semantic_check.py INPUT.json OUTPUT.json
Input is {"html": string, "base_url": optional absolute HTTP(S) URL};
output is {"markdown": string}.  Alternate equivalent Markdown is accepted.
"""
from __future__ import annotations

from html.parser import HTMLParser
import json
import re
import sys
from typing import Any
from urllib.parse import urljoin, urlsplit

from markdown_it import MarkdownIt
from markdown_it.common.utils import unescapeAll

DEFAULT_BASE = 'https://docs.example.test/'
_URL_NORMALIZER = MarkdownIt('commonmark')


def normalize_destination(base: str, target: str) -> str:
    # Match the parser's unavoidable encoding, without decoding reserved escapes.
    value = _URL_NORMALIZER.normalizeLink(urljoin(base, target))
    scheme = re.match(r'[A-Za-z][A-Za-z0-9+.-]*:', value)
    if scheme:
        value = scheme.group().lower() + value[scheme.end():]
    parts = urlsplit(value)
    if parts.netloc:
        # Preserve userinfo and port exactly; only the hostname is case-insensitive.
        userinfo, separator, hostport = parts.netloc.rpartition('@')
        prefix = userinfo + separator if separator else ''
        if not separator:
            hostport = parts.netloc
        upper = hostport.upper()
        if upper.startswith('%5B') and '%5D' in upper:
            end = upper.index('%5D') + 3
            host, port = hostport[:end], hostport[end:]
            # An IPv6 zone/interface identifier is not an address hex digit.
            zone = host.upper().find('%25')
            host = host.lower() if zone < 0 else host[:zone].lower() + host[zone:]
        else:
            host, separator, port = hostport.partition(':')
            host = host.lower()
            port = separator + port if separator else ''
        authority = prefix + host + port
        start = len(parts.scheme) + 3 if parts.scheme else 2
        value = value[:start] + authority + value[start + len(parts.netloc):]
    # Hex digit case is insignificant, but %2F remains distinct from literal /.
    return re.sub(r'%[0-9A-Fa-f]{2}', lambda match: match.group().upper(), value)

VOID = {'br', 'img', 'hr'}
DROP = {'script', 'style', 'template'}
WRAPPERS = {'div', 'section', 'article'}
INLINE = {'span', 'strong', 'b', 'em', 'i', 'del', 's', 'code', 'br', 'a', 'img'}
BLOCK = {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote', 'ul', 'ol', 'pre', 'hr', 'table'}
STYLE = {'strong': 'strong', 'b': 'strong', 'em': 'em', 'i': 'em', 'del': 'del', 's': 'del'}


class Node:
    def __init__(self, tag: str, attrs: dict[str, str] | None = None):
        self.tag = tag
        self.attrs = attrs or {}
        self.children: list[Node | str] = []


class DOM(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node('root')
        self.stack = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        node = Node(tag, {key: value or '' for key, value in attrs})
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID:
            return
        if len(self.stack) < 2 or self.stack[-1].tag != tag:
            raise ValueError('HTML must use properly nested, explicitly closed elements: ' + tag)
        self.stack.pop()

    def handle_data(self, data: str) -> None:
        self.stack[-1].children.append(data)

    def finish(self, source: str) -> Node:
        self.feed(source)
        self.close()
        if len(self.stack) != 1:
            raise ValueError('Unclosed HTML element: ' + self.stack[-1].tag)
        return self.root


def literal(nodes: list[Node | str]) -> str:
    return ''.join(node if isinstance(node, str) else
                   '' if node.tag in DROP else literal(node.children) for node in nodes)


def code_content(text: str) -> str:
    text = text.replace('\r\n', '\n')
    return text if text.endswith('\n') else text + '\n'


def decorate(atom: dict[str, Any], styles: tuple[str, ...], link: dict[str, Any] | None) -> dict[str, Any]:
    if styles:
        atom['styles'] = sorted(set(styles))
    if link is not None:
        atom['link'] = link
    return atom


def normalize_inline(atoms: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Collapse text whitespace; ignore decoration on whitespace, not words/code."""
    result: list[dict[str, Any]] = []
    pending_space = False

    def append(atom: dict[str, Any]) -> None:
        if (result and atom['type'] == 'text' and result[-1]['type'] == 'text'
                and {k: v for k, v in atom.items() if k != 'text'}
                == {k: v for k, v in result[-1].items() if k != 'text'}):
            result[-1]['text'] += atom['text']
        else:
            result.append(dict(atom))

    for atom in atoms:
        if atom['type'] == 'text':
            for part in re.findall(r'\s+|\S+', atom['text']):
                if part.isspace():
                    pending_space = True
                    continue
                if pending_space and result and result[-1]['type'] != 'break':
                    append({'type': 'text', 'text': ' '})
                pending_space = False
                append({**atom, 'text': part})
        elif atom['type'] == 'break':
            pending_space = False
            append({'type': 'break'})
        else:
            if pending_space and result and result[-1]['type'] != 'break':
                append({'type': 'text', 'text': ' '})
            pending_space = False
            append(atom)
    return result


def html_inline(nodes: list[Node | str], base: str,
                styles: tuple[str, ...] = (), link: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    atoms: list[dict[str, Any]] = []
    for node in nodes:
        if isinstance(node, str):
            atoms.append(decorate({'type': 'text', 'text': node}, styles, link))
        elif node.tag in DROP:
            continue
        elif node.tag in STYLE:
            atoms.extend(html_inline(node.children, base, styles + (STYLE[node.tag],), link))
        elif node.tag == 'span':
            atoms.extend(html_inline(node.children, base, styles, link))
        elif node.tag == 'a':
            if link is not None:
                raise ValueError('Nested links are outside the supported HTML domain.')
            target = {'destination': normalize_destination(base, node.attrs.get('href', '')),
                      'title': node.attrs.get('title')}
            atoms.extend(html_inline(node.children, base, styles, target))
        elif node.tag == 'img':
            atoms.append(decorate({'type': 'image', 'destination': normalize_destination(base, node.attrs.get('src', '')),
                                   'alt': node.attrs.get('alt', ''), 'title': node.attrs.get('title')}, styles, link))
        elif node.tag == 'code':
            atoms.append(decorate({'type': 'code', 'text': literal(node.children)}, styles, link))
        elif node.tag == 'br':
            atoms.append({'type': 'break'})
        else:
            raise ValueError('Unsupported inline HTML element: ' + node.tag)
    return atoms


def html_blocks(nodes: list[Node | str], base: str) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    pending: list[Node | str] = []

    def flush() -> None:
        content = normalize_inline(html_inline(pending, base))
        pending.clear()
        if content:
            blocks.append({'type': 'paragraph', 'content': content})

    for node in nodes:
        if isinstance(node, str) or node.tag in INLINE:
            pending.append(node)
            continue
        if node.tag in DROP:
            continue
        flush()
        tag = node.tag
        if tag in WRAPPERS:
            blocks.extend(html_blocks(node.children, base))
        elif tag == 'p':
            content = normalize_inline(html_inline(node.children, base))
            if content:
                blocks.append({'type': 'paragraph', 'content': content})
        elif tag in {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}:
            blocks.append({'type': 'heading', 'level': int(tag[1]),
                           'content': normalize_inline(html_inline(node.children, base))})
        elif tag == 'blockquote':
            blocks.append({'type': 'quote', 'blocks': html_blocks(node.children, base)})
        elif tag in {'ul', 'ol'}:
            items = []
            for item in node.children:
                if isinstance(item, str):
                    if item.strip():
                        raise ValueError('List text must be inside li.')
                elif item.tag in DROP:
                    continue
                elif item.tag == 'li':
                    items.append(html_blocks(item.children, base))
                else:
                    raise ValueError('Lists must contain li elements.')
            block: dict[str, Any] = {'type': 'list', 'ordered': tag == 'ol', 'items': items}
            if tag == 'ol':
                block['start'] = int(node.attrs.get('start', '1'))
            blocks.append(block)
        elif tag == 'pre':
            language = ''
            code_nodes = [child for child in node.children if isinstance(child, Node) and child.tag == 'code']
            if code_nodes:
                for name in code_nodes[0].attrs.get('class', '').split():
                    if name.startswith('language-') and name[9:]:
                        language = name[9:]
                        break
            blocks.append({'type': 'code_block', 'text': code_content(literal(node.children)),
                           'language': language})
        elif tag == 'hr':
            blocks.append({'type': 'hr'})
        elif tag == 'table':
            rows: list[Node] = []

            def collect(children: list[Node | str]) -> None:
                for child in children:
                    if isinstance(child, str) or child.tag in DROP:
                        continue
                    if child.tag == 'tr':
                        rows.append(child)
                    elif child.tag in {'thead', 'tbody', 'tfoot'}:
                        collect(child.children)
                    else:
                        raise ValueError('Unsupported table child: ' + child.tag)
            collect(node.children)
            if not rows:
                raise ValueError('Tables require a header row.')
            cells = [[cell for cell in row.children if isinstance(cell, Node) and cell.tag in {'th', 'td'}]
                     for row in rows]
            count = len(cells[0])
            if not count or any(len(row) != count for row in cells):
                raise ValueError('Tables must be rectangular.')
            if any(cell.tag != 'th' for cell in cells[0]) or any(cell.tag != 'td' for row in cells[1:] for cell in row):
                raise ValueError('Tables require one th header row followed by td data rows.')
            align = [cell.attrs.get('align', '').lower() for cell in cells[0]]
            if any(value not in {'', 'left', 'right', 'center'} for value in align):
                raise ValueError('Unsupported table alignment.')
            content = [[normalize_inline(html_inline(cell.children, base)) for cell in row] for row in cells]
            blocks.append({'type': 'table', 'align': align, 'header': content[0], 'rows': content[1:]})
        else:
            raise ValueError('Unsupported block HTML element: ' + tag)
    flush()
    return blocks


def image_alt(tokens: list[Any]) -> str:
    # Image children retain text_special tokens for escaped punctuation/entities.
    # Extract text ourselves: MarkdownIt's renderer drops those and code spans.
    parts = []
    for token in tokens:
        if token.type in {'text', 'text_special', 'code_inline'}:
            parts.append(token.content)
        elif token.type in {'softbreak', 'hardbreak'}:
            parts.append('\n')
        elif token.type == 'image':
            parts.append(image_alt(token.children or []))
    return ''.join(parts)


def md_inline(tokens: list[Any], base: str, parser: MarkdownIt) -> list[dict[str, Any]]:
    atoms: list[dict[str, Any]] = []
    styles: list[str] = []
    links: list[dict[str, Any]] = []
    for token in tokens:
        kind = token.type
        current_link = links[-1] if links else None
        if kind in {'strong_open', 'em_open', 's_open'}:
            styles.append({'strong_open': 'strong', 'em_open': 'em', 's_open': 'del'}[kind])
        elif kind in {'strong_close', 'em_close', 's_close'}:
            expected = {'strong_close': 'strong', 'em_close': 'em', 's_close': 'del'}[kind]
            if not styles or styles[-1] != expected:
                raise ValueError('Unexpected inline style nesting.')
            styles.pop()
        elif kind == 'link_open':
            links.append({'destination': normalize_destination(base, token.attrGet('href') or ''),
                          'title': token.attrGet('title')})
        elif kind == 'link_close':
            links.pop()
        elif kind in {'text', 'text_special'}:
            atoms.append(decorate({'type': 'text', 'text': token.content}, tuple(styles), current_link))
        elif kind == 'softbreak':
            atoms.append({'type': 'text', 'text': ' '})
        elif kind == 'hardbreak':
            atoms.append({'type': 'break'})
        elif kind == 'code_inline':
            atoms.append(decorate({'type': 'code', 'text': token.content}, tuple(styles), current_link))
        elif kind == 'image':
            alt = image_alt(token.children or [])
            atoms.append(decorate({'type': 'image', 'destination': normalize_destination(base, token.attrGet('src') or ''),
                                   'alt': alt, 'title': token.attrGet('title')}, tuple(styles), current_link))
        elif kind in {'html_inline', 'html_block'}:
            raise ValueError('Raw HTML is not permitted in Markdown output.')
        else:
            raise ValueError('Unsupported Markdown inline token: ' + kind)
    return normalize_inline(atoms)


def markdown_blocks(markdown: str, base: str) -> list[dict[str, Any]]:
    parser = MarkdownIt('commonmark').enable(['table', 'strikethrough'])
    tokens = parser.parse(markdown)

    def reject_html(items: list[Any]) -> None:
        for item in items:
            if item.type in {'html_inline', 'html_block'}:
                raise ValueError('Raw HTML is not permitted in Markdown output.')
            if item.children:
                reject_html(item.children)
    reject_html(tokens)
    root: list[dict[str, Any]] = []
    stack = [root]
    for token in tokens:
        if token.type in {'html_inline', 'html_block'}:
            raise ValueError('Raw HTML is not permitted in Markdown output.')
        if token.nesting == -1:
            stack.pop()
        else:
            node = {'token': token, 'children': []}
            stack[-1].append(node)
            if token.nesting == 1:
                stack.append(node['children'])

    def inline(children: list[dict[str, Any]]) -> list[dict[str, Any]]:
        atoms = []
        for child in children:
            token = child['token']
            if token.type != 'inline':
                raise ValueError('Expected inline Markdown content, got ' + token.type)
            atoms.extend(md_inline(token.children or [], base, parser))
        return normalize_inline(atoms)

    def blocks(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        for node in nodes:
            token = node['token']
            children = node['children']
            kind = token.type
            if kind == 'paragraph_open':
                content = inline(children)
                if content:
                    result.append({'type': 'paragraph', 'content': content})
            elif kind == 'heading_open':
                result.append({'type': 'heading', 'level': int(token.tag[1]), 'content': inline(children)})
            elif kind == 'blockquote_open':
                result.append({'type': 'quote', 'blocks': blocks(children)})
            elif kind in {'bullet_list_open', 'ordered_list_open'}:
                entry: dict[str, Any] = {'type': 'list', 'ordered': kind == 'ordered_list_open',
                                        'items': [blocks(item['children']) for item in children]}
                if kind == 'ordered_list_open':
                    entry['start'] = int(token.attrGet('start') or 1)
                result.append(entry)
            elif kind in {'fence', 'code_block'}:
                # CommonMark language is the first whitespace-delimited info word.
                info = unescapeAll(token.info).split()
                language = info[0] if info else ''
                result.append({'type': 'code_block', 'text': code_content(token.content), 'language': language})
            elif kind == 'hr':
                result.append({'type': 'hr'})
            elif kind == 'table_open':
                rows = []
                for section in children:
                    if section['token'].type == 'tr_open':
                        rows.append(section)
                    else:
                        rows.extend(section['children'])
                if not rows:
                    raise ValueError('Markdown table has no header.')
                header = rows[0]['children']
                align = []
                for cell in header:
                    style = cell['token'].attrGet('style') or ''
                    match = re.fullmatch(r'text-align:(left|right|center)', style)
                    align.append(match.group(1) if match else '')
                content = [[inline(cell['children']) for cell in row['children']] for row in rows]
                result.append({'type': 'table', 'align': align, 'header': content[0], 'rows': content[1:]})
            else:
                raise ValueError('Unsupported Markdown block token: ' + kind)
        return result
    return blocks(root)


def differences(expected: Any, actual: Any, path: str = '$', limit: int = 12) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []

    def visit(left: Any, right: Any, where: str) -> None:
        if len(errors) >= limit:
            return
        if type(left) is not type(right):
            errors.append({'code': 'SEMANTIC_MISMATCH', 'path': where, 'expected': left, 'actual': right})
        elif isinstance(left, dict):
            if left.keys() != right.keys():
                errors.append({'code': 'SEMANTIC_MISMATCH', 'path': where, 'expected': left, 'actual': right})
            else:
                for key in left:
                    visit(left[key], right[key], where + '.' + key)
        elif isinstance(left, list):
            if len(left) != len(right):
                errors.append({'code': 'SEMANTIC_MISMATCH', 'path': where + '.length',
                               'expected': len(left), 'actual': len(right)})
            for index, (a, b) in enumerate(zip(left, right)):
                visit(a, b, f'{where}[{index}]')
        elif left != right:
            errors.append({'code': 'SEMANTIC_MISMATCH', 'path': where, 'expected': left, 'actual': right})
    visit(expected, actual, path)
    return errors


def compare(html: Any, markdown: Any, base_url: str = DEFAULT_BASE) -> dict[str, Any]:
    report: dict[str, Any] = {'valid': False, 'expected': None, 'actual': None, 'errors': []}
    if type(html) is not str or type(markdown) is not str or type(base_url) is not str:
        report['errors'] = [{'code': 'TYPE', 'message': 'html, markdown, and base_url must be strings.'}]
        return report
    try:
        parsed_base = urlsplit(base_url)
    except ValueError as exc:
        report['errors'] = [{'code': 'BASE_URL', 'message': str(exc)}]
        return report
    if parsed_base.scheme not in {'http', 'https'} or not parsed_base.netloc:
        report['errors'] = [{'code': 'BASE_URL', 'message': 'base_url must be an absolute HTTP(S) URL.'}]
        return report
    try:
        report['expected'] = html_blocks(DOM().finish(html).children, base_url)
    except (ValueError, RecursionError) as exc:
        report['errors'] = [{'code': 'HTML_INPUT', 'message': str(exc)}]
        return report
    try:
        report['actual'] = markdown_blocks(markdown, base_url)
    except (ValueError, RecursionError) as exc:
        report['errors'] = [{'code': 'MARKDOWN_OUTPUT', 'message': str(exc)}]
        return report
    report['errors'] = differences(report['expected'], report['actual'])
    report['valid'] = not report['errors']
    return report


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print('Usage: python semantic_check.py INPUT.json OUTPUT.json', file=sys.stderr)
        return 2
    try:
        with open(argv[0], encoding='utf-8') as stream:
            request = json.load(stream)
        with open(argv[1], encoding='utf-8') as stream:
            response = json.load(stream)
        if type(request) is not dict or type(response) is not dict:
            raise ValueError('Input and output must be JSON objects.')
        report = compare(request.get('html'), response.get('markdown'), request.get('base_url', DEFAULT_BASE))
    except (OSError, ValueError, RecursionError) as exc:
        print(json.dumps({'valid': False, 'expected': None, 'actual': None,
                          'errors': [{'code': 'INPUT', 'message': str(exc)}]}))
        return 2
    print(json.dumps(report, ensure_ascii=True, separators=(',', ':')))
    return 0 if report['valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
