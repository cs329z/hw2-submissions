"""Small original HTML fragment tree shared by the migration implementations."""
from dataclasses import dataclass, field
from html.parser import HTMLParser

VOID = {"br", "hr", "img", "area", "base", "col", "embed", "input",
        "link", "meta", "param", "source", "track", "wbr"}
IGNORED = {"script", "style", "template"}

@dataclass
class Node:
    tag: str
    attrs: dict = field(default_factory=dict)
    children: list = field(default_factory=list)

class FragmentParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, dict(attrs))
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)

def parse_fragment(source):
    parser = FragmentParser()
    parser.feed(source)
    parser.close()
    return parser.root

def text_content(node):
    if isinstance(node, str):
        return node
    if node.tag in IGNORED:
        return ""
    return "".join(text_content(child) for child in node.children)
