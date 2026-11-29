#!/usr/bin/env python3
"""Hand-worked independent semantic controls. Prints a JSON evidence report."""
from __future__ import annotations

import importlib.util
import html as html_module
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]


def load(relative):
    spec = importlib.util.spec_from_file_location('semantic_' + relative.split('/')[0], ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.compare


def cases():
    rows = []

    def add(name, html, markdown, valid=True, base='https://docs.example.test/guide/page.html'):
        rows.append((name, html, markdown, valid, base))

    add('plain_entities_and_whitespace', '<p>  A &amp; B\n C &lt; D &copy;  </p>', 'A &amp; B C &lt; D ©')
    add('softbreak_is_space', '<p>one two</p>', 'one\ntwo')
    add('text_corruption', '<p>one two</p>', 'one three', False)
    add('paragraph_loss', '<p>one</p><p>two</p>', 'one two', False)
    add('setext_heading_alternative', '<h1>Title &amp; text</h1>', 'Title & text\n===')
    add('atx_heading_alternative', '<h2>Title</h2>', '## Title ##')
    add('wrong_heading_level', '<h2>Title</h2>', '# Title', False)
    add('nested_style_order_irrelevant', '<p><strong><em>both words</em></strong></p>', '*__both words__*')
    add('style_synonyms', '<p><b>bold</b> <i>italic</i> <s>gone</s></p>', '__bold__ *italic* ~~gone~~')
    add('style_removed', '<p><strong>bold</strong> words</p>', 'bold words', False)
    add('style_moved', '<p><strong>bold</strong> words</p>', 'bold **words**', False)
    add('whitespace_style_ignored', '<p>one<strong> </strong>two</p>', 'one two')
    add('adjacent_equal_style_merged', '<p><strong>alpha beta</strong></p>', '**alpha** **beta**')
    add('inline_wrapper_unwrapped', '<p>A <span>clean <span>word</span></span>.</p>', 'A clean word.')
    add('block_wrappers_unwrapped', '<article><section><h2>Head</h2><div><p>Body</p></div></section></article>',
        '## Head\n\nBody')
    add('dropped_noncontent', '<p>A<!-- comment --> B<script>bad()</script><style>.bad{}</style><template><p>hidden</p></template> C</p>',
        'A B C')
    add('drop_script_text_leaked', '<p>A<script>secret</script> B</p>', 'Asecret B', False)
    add('literal_markdown_punctuation', '<p>*literal* [x] `tick` # header ![alt] ~~gone~~</p>',
        r'\*literal\* \[x\] \`tick\` \# header !\[alt\] \~\~gone\~\~')
    add('literal_accidentally_formatted', '<p>*literal*</p>', '*literal*', False)
    add('literal_html_escaped', '<p>&lt;em&gt;text&lt;/em&gt;</p>', '&lt;em&gt;text&lt;/em&gt;')
    add('hardbreak_backslash', '<p>first<br>second</p>', 'first\\\nsecond')
    add('hardbreak_two_spaces', '<p>first<br>second</p>', 'first  \nsecond')
    add('hardbreak_lost', '<p>first<br>second</p>', 'first\nsecond', False)
    add('relative_link_title', '<p><a href="../target?q=a&amp;x=2#part" title="Read this">read</a></p>',
        '[read](../target?q=a&x=2#part "Read this")')
    add('absolute_equivalent_link', '<p><a href="../target#x">read</a></p>',
        '[read](https://docs.example.test/target#x)')
    add('reference_link_alternative', '<p><a href="/reference" title="Reference">read</a></p>',
        '[read][ref]\n\n[ref]: /reference "Reference"')
    add('link_parens_query_percent', '<p><a href="/a(b)?x=%2F#f">read</a></p>',
        '[read](</a(b)?x=%2F#f>)')
    add('link_title_quote_escaped', '<p><a href="/x" title="say &quot;hi&quot;">read</a></p>',
        '[read](/x "say \\"hi\\"")')
    add('styled_link', '<p><a href="/x"><strong>bold words</strong></a></p>', '[**bold words**](/x)')
    add('wrong_link_destination', '<p><a href="/right">read</a></p>', '[read](/wrong)', False)
    add('link_title_lost', '<p><a href="/x" title="title">read</a></p>', '[read](/x)', False)
    add('image_metadata', '<p><img src="../img(a).png?x=1&amp;y=2" alt="A &amp; B" title="Picture"></p>',
        '![A & B](<../img(a).png?x=1&y=2> "Picture")')
    add('image_alt_formatting_equivalence', '<p><img src="/x.png" alt="bold words"></p>', '![**bold** words](/x.png)')
    add('image_alt_lost', '<p><img src="/x.png" alt="Meaning"></p>', '![](/x.png)', False)
    add('image_source_lost', '<p><img src="/right.png" alt="A"></p>', '![A](/wrong.png)', False)
    add('linked_image', '<p><a href="/target"><img src="/x.png" alt="A"></a></p>', '[![A](/x.png)](/target)')
    add('inline_code_internal_spaces', '<p><code>a  b</code></p>', '`a  b`')
    add('inline_code_all_spaces', '<p><code>   </code></p>', '`   `')
    add('inline_code_boundary_spaces', '<p><code> a </code></p>', '`  a  `')
    add('inline_code_backticks', '<p><code>`x`</code></p>', '`` `x` ``')
    add('inline_code_multiple_backticks', '<p><code>a``b`c</code></p>', '```a``b`c```')
    add('inline_code_spaces_lost', '<p><code>a  b</code></p>', '`a b`', False)
    add('inline_code_became_text', '<p><code>x</code></p>', 'x', False)
    add('pre_indented_alternative', '<pre>a\n  b</pre>', '    a\n      b\n')
    add('pre_fenced_alternative', '<pre><code class="other language-python language-js">x\n\n</code></pre>',
        '~~~python\nx\n\n~~~')
    add('pre_crlf_normalized', '<pre>first\r\nsecond</pre>', '```\nfirst\nsecond\n```')
    add('pre_fence_in_content', '<pre><code>```\nend\n</code></pre>', '~~~~\n```\nend\n~~~~')
    add('pre_extra_newline_lost', '<pre>x\n\n</pre>', '```\nx\n```', False)
    add('pre_language_lost', '<pre><code class="language-js">x</code></pre>', '```\nx\n```', False)
    add('hr_alternative', '<p>above</p><hr><p>below</p>', 'above\n\n* * *\n\nbelow')
    add('hr_lost', '<p>above</p><hr><p>below</p>', 'above\n\nbelow', False)
    add('tight_list_equivalent', '<ul><li><p>one</p></li><li><p>two</p></li></ul>', '- one\n- two')
    add('loose_list_equivalent', '<ul><li>one</li><li>two</li></ul>', '+ one\n\n+ two')
    add('ordered_start', '<ol start="7"><li>seven</li><li>eight</li></ol>', '7. seven\n8. eight')
    add('ordered_marker_alternative', '<ol start="7"><li>seven</li><li>eight</li></ol>', '7) seven\n1) eight')
    add('ordered_start_wrong', '<ol start="7"><li>seven</li><li>eight</li></ol>', '1. seven\n2. eight', False)
    add('ordered_type_wrong', '<ol><li>one</li></ol>', '- one', False)
    add('nested_list', '<ul><li>parent<ul><li>child</li></ul></li><li>sibling</li></ul>',
        '- parent\n  - child\n- sibling')
    add('nested_list_flattened', '<ul><li>parent<ul><li>child</li></ul></li></ul>', '- parent\n- child', False)
    add('list_multiple_paragraphs', '<ul><li><p>first</p><p>second</p></li><li>last</li></ul>',
        '- first\n\n  second\n\n- last')
    add('nested_quote', '<blockquote><p>outer</p><blockquote><p>inner</p></blockquote></blockquote>',
        '> outer\n>\n>> inner')
    add('quote_flattened', '<blockquote><p>outer</p><blockquote><p>inner</p></blockquote></blockquote>',
        '> outer\n>\n> inner', False)
    add('quote_inside_list', '<ul><li><p>item</p><blockquote><p>quoted</p></blockquote></li></ul>',
        '- item\n\n  > quoted')
    add('code_inside_list', '<ul><li><p>item</p><pre><code class="language-py">x\n</code></pre></li></ul>',
        '- item\n\n  ```py\n  x\n  ```')
    table = '<table><thead><tr><th align="left">Name</th><th align="right">Value</th></tr></thead><tbody><tr><td>a|b</td><td><code>x|y</code></td></tr></tbody></table>'
    table_md = '| Name | Value |\n| :--- | ---: |\n| a\\|b | `x\\|y` |'
    add('table_escaped_pipes', table, table_md)
    add('table_structure_wrapper_equivalent', table.replace('<thead>', '').replace('</thead>', '').replace('<tbody>', '').replace('</tbody>', ''), table_md)
    add('table_pipe_not_escaped', table, '| Name | Value |\n| :--- | ---: |\n| a|b | `x|y` |', False)
    add('table_alignment_lost', table, '| Name | Value |\n| --- | --- |\n| a\\|b | `x\\|y` |', False)
    add('table_row_lost', table, '| Name | Value |\n| :--- | ---: |', False)
    add('center_aligned_table', '<table><tr><th align="center">Center</th></tr><tr><td><em>word</em></td></tr></table>',
        '| Center |\n| :---: |\n| *word* |')
    add('table_inside_quote', '<blockquote>' + table + '</blockquote>',
        '\n'.join('> ' + line for line in table_md.splitlines()))
    add('table_inside_list', '<ul><li><p>item</p>' + table + '</li></ul>',
        '- item\n\n' + '\n'.join('  ' + line for line in table_md.splitlines()))
    add('raw_html_block_shortcut', '<p>text</p>', '<p>text</p>', False)
    add('raw_html_inline_shortcut', '<p><strong>text</strong></p>', '<strong>text</strong>', False)
    add('raw_html_comment_rejected', '<p>text</p>', 'text\n\n<!-- hidden -->', False)
    add('image_escaped_brackets', '<p><img src="/x.png" alt="[image]"></p>', r'![\[image\]](/x.png)')
    add('image_escaped_punctuation', '<p><img src="/x.png" alt="*image* &amp; [x]"></p>',
        r'![\*image\* &amp; \[x\]](/x.png)')
    add('image_code_alt', '<p><img src="/x.png" alt="code text"></p>', '![`code` text](/x.png)')
    add('image_raw_html_child_rejected', '<p><img src="/x.png" alt="text"></p>', '![<b>text</b>](/x.png)', False)
    add('fence_language_entities', '<pre><code class="language-c&amp;c">x</code></pre>',
        '```c&amp;c\nx\n```')
    add('invalid_base_url_safe', '<p>x</p>', 'x', False, 'https://[bad')
    # URL normalization is imposed by the Markdown parser, not converter choice.
    url_edges = [
        ('pipe', '/a|b', '/a%7Cb'),
        ('angle_query', '/?q=<3>', '/?q=%3C3%3E'),
        ('square_path', '/a[b]', '/a%5Bb%5D'),
        ('square_query_fragment', '/?q=[]#[]', '/?q=%5B%5D#%5B%5D'),
        ('braces', '/a{b}', '/a%7Bb%7D'),
        ('backslash', '/a\\b', '/a%5Cb'),
        ('caret', '/a^b', '/a%5Eb'),
        ('backtick', '/a' + chr(96) + 'b', '/a%60b'),
        ('quote', '/a"b', '/a%22b'),
        ('bare_percent', '/a%b', '/a%25b'),
        ('ipv6', 'https://[2001:db8::1]/a', 'https://%5B2001:db8::1%5D/a'),
        ('host_case_equivalent', 'https://EXAMPLE.COM/Case', 'https://example.com/Case'),
        ('scheme_case_equivalent', 'HTTP://EXAMPLE.COM/Case', 'http://example.com/Case'),
        ('ipv6_case_equivalent', 'https://[2001:DB8::AB]/a', 'https://%5B2001:db8::ab%5D/a'),
        ('userinfo_port_preserved', 'https://Name:Pass@EXAMPLE.COM:8443/Case', 'https://Name:Pass@example.com:8443/Case'),
        ('percent_case_equivalent', '/a%2f?q=%7e', '/a%2F?q=%7E'),
        ('mailto', 'mailto:Person@EXAMPLE.COM', 'mailto:Person@EXAMPLE.COM'),
    ]
    for name, source, target in url_edges:
        attr = html_module.escape(source, quote=True)
        add('url_link_' + name, '<p><a href="' + attr + '">read</a></p>',
            '[read](<' + target + '>)')
        add('url_image_' + name, '<p><img src="' + attr + '" alt="image"></p>',
            '![image](<' + target + '>)')
    add('url_raw_pipe_markdown_alternative', '<p><a href="/a|b">read</a></p>', '[read](</a|b>)')
    add('url_raw_brackets_markdown_alternative', '<p><a href="/a[b]">read</a></p>', '[read](</a[b]>)')
    add('url_base_is_normalized_after_join', '<p><a href="child">read</a></p>',
        '[read](<https://docs.example.test/a%5Bb%5D/child>)', True, 'https://docs.example.test/a[b]/')
    for name, source, target in [
        ('reserved_slash', '/a%2Fb', '/a/b'),
        ('reserved_question', '/a%3Fb', '/a?b'),
        ('reserved_fragment', '/a%23b', '/a#b'),
        ('double_encoding', '/a|b', '/a%257Cb'),
        ('host_change', 'https://right.example/a', 'https://wrong.example/a'),
        ('path_change', '/right|name', '/wrong%7Cname'),
        ('query_change', '/?q=[]', '/?q=%5Bwrong%5D'),
        ('fragment_change', '/a#one', '/a#two'),
        ('wrong_relative_resolution', '../target', '/guide/target'),
        ('path_case', '/Guide', '/guide'),
        ('query_case', '/?key=Value', '/?key=value'),
        ('userinfo_case', 'https://Name:Pass@example.com/a', 'https://name:pass@example.com/a'),
        ('port_changed', 'https://example.com:8443/a', 'https://example.com:8444/a'),
    ]:
        attr = html_module.escape(source, quote=True)
        add('url_reject_' + name, '<p><a href="' + attr + '">read</a></p>',
            '[read](<' + target + '>)', False)
        add('url_image_reject_' + name, '<p><img src="' + attr + '" alt="image"></p>',
            '![image](<' + target + '>)', False)
    return rows


def main():
    checks = [('private', load('tests/semantic_check.py')), ('public', load('environment/semantic_check.py'))]
    controls = cases()
    failures = []
    counts = {'cases': len(controls), 'expected_valid': sum(c[3] for c in controls),
              'expected_invalid': sum(not c[3] for c in controls), 'private_passed': 0, 'public_passed': 0}
    for name, html, markdown, valid, base in controls:
        for label, compare in checks:
            try:
                report = compare(html, markdown, base)
                if report['valid'] is valid:
                    counts[label + '_passed'] += 1
                else:
                    failures.append({'name': name, 'checker': label, 'expected_valid': valid, 'report': report})
            except Exception as exc:
                failures.append({'name': name, 'checker': label, 'exception': repr(exc)})
    print(json.dumps({'all_expectations_met': not failures, 'counts': counts, 'failures': failures}, indent=2))
    return int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
