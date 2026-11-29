# Documentation migration contract

## Purpose and interface

Repair the supplied HTML-to-Markdown converter so a documentation migration
preserves document meaning and structure. This is an original repair task; it
does not require matching another converter's exact Markdown formatting.

Run python -S /app/submission/main.py. Read one UTF-8 JSON object from stdin:
{"html":"<p>Hello <strong>world</strong>.</p>","base_url":"https://docs.example.test/guide/"}
The html field is required. base_url is optional and defaults to
https://docs.example.test/. Write {"markdown":"..."} to stdout and exit 0.
Send diagnostics to stderr. The output must be finite valid JSON, with markdown
a string. Its Markdown must represent the supported source semantics below.

## Input domain

Inputs are well-formed HTML fragments with explicitly closed non-void tags,
standard HTML entities, and nesting at most 8. HTML is at most 20,000 characters.
Void elements are br, hr and img. No browser scripting, styling, malformed HTML
repair, embedded SVG, or full-webpage extraction is required.

Supported blocks: p, h1 through h6, blockquote, ul, ol, li, pre, hr, table.
Table wrappers thead/tbody and rows tr are supported, with th header cells and
td body cells. The first row contains headers. Tables are rectangular, with no
rowspan, colspan, caption, or nested table. Cells contain inline content only,
without br or block elements. An optional align attribute on a header cell is
left, center or right and determines that column's alignment.

Supported inline elements: strong/b, em/i, del/s, code, br, a, img.
Block wrappers div, section and article are transparent containers. Inline span
is transparent. Ignore comments and entire script, style and template subtrees.
Other tags and attributes are outside the tested contract, except those below.

All paragraphs and list items contain nonempty visible content. Lists contain
at least one item. Headings contain no br. Input contains no bare carriage
return characters (CRLF line endings are supported). A hard break
br occurs internally between visible inline content, not as the last or only
content of a block. Formatting spans strong/em/del occur at word boundaries,
contain visible word text/code/links, and may nest. Intraword/punctuation-only
formatting spans and immediately adjacent separate formatting spans without
whitespace are outside scope. These restrictions keep all tested structures
representable using native Markdown.

There are no nested links. Link labels are nonempty. URL inputs are ASCII,
contain no raw whitespace, and are relative URLs or use http, https or mailto;
parentheses, query strings, fragments and percent escapes are allowed.
Link/image title attributes contain no line breaks. Image alt is plain text
and may be empty. A linked image is supported.

## Required semantics

- Preserve paragraph boundaries, heading levels, horizontal rules, blockquote
  nesting, list nesting and item boundaries. Lists can contain multiple
  paragraphs, nested lists, quotes, fenced code and tables.
- Preserve an ordered list's starting number (ol start, 1 by default, an integer from
  1 through 999). Bullet character, later item numbering, list indentation style, and
  tight/loose list rendering may vary if the parsed structure is equivalent.
- Preserve strong, emphasis and strikethrough. Equivalent nesting order of
  inline styles is accepted; redundant identical styles do not matter.
- Preserve literal visible text, including characters that resemble Markdown
  syntax. Source text such as [label](url), *stars*, # headings, or <tags> must
  not accidentally become new formatting.
- Collapse HTML whitespace outside code to ordinary single spaces. Trim
  boundary whitespace of paragraphs, headings and table cells. Whitespace's
  styling is not significant. Markdown soft line breaks count as spaces.
  Explicit HTML br must remain a hard line break.
- Inline code is nonempty and contains no line breaks. Preserve its exact text, including
  leading/trailing spaces, all-space content and embedded backticks.
- Preformatted blocks preserve whitespace and text with CRLF normalized to LF.
  A missing final newline is equivalent to one final newline; additional final
  blank lines are significant. An optional code child with class language-X
  supplies the code block language X. Otherwise the language is empty.
- Resolve a href and img src against base_url using ordinary URL joining
  (equivalent to Python urllib.parse.urljoin). Entity decoding occurs first.
  Compare resolved destinations after markdown-it-py 4.2.0's normalizeLink
  normalization, which is also applied when it parses Markdown destinations.
  This accepts the parser's required percent encoding of raw characters such as
  pipe, angle/square brackets (including IPv6 host brackets), braces, backslash,
  caret, backtick and double quote. Bare percent signs are encoded as %25.
  Existing valid percent escapes are preserved; normalization does not decode
  them or erase reserved separators: /a%2Fb remains different from /a/b.
  Scheme and hostname case and valid percent-escape hex case are equivalent.
  Userinfo and port spelling, path/query case, and reserved escapes remain
  significant; for example, /Guide differs from /guide.
  Preserve link title and image alt/title.
- Preserve table dimensions, header/body cell content and column alignment,
  including inline formatting, code and literal pipes inside cells.
- Omit ignored subtrees completely while retaining surrounding content.
- Use native Markdown rather than raw HTML. Raw HTML block/inline tokens,
  including HTML comments, are not accepted. Backslash escapes and character
  entities representing literal text are accepted.

The verifier parses Markdown using markdown-it-py 4.2.0 in CommonMark mode with
table and strikethrough extensions, then compares normalized semantic structure
with the source. This is a defined subset of Markdown, not every GitHub feature.
Equivalent bullet markers, emphasis markers, code fences, and link forms are
accepted. It does not compare your output byte-for-byte with the oracle.

## Development and deployment

The supplied parser/renderer is a starting implementation with defects. You may
rewrite it. The public semantic checker describes the same comparison used for
grading, but private examples are separate. Use your own combinations of the
documented features to find regressions.

Only regular files and directories under /app/submission are copied to a fresh
writable offline verification environment; no symlinks/special files. Your
converter runs as an unprivileged user with Python 3.12 -S and the standard
library. The public checker and markdown-it-py are development tools, not
submission dependencies. Do not invoke an existing converter such as pandoc or
download converter implementations.

Each invocation has a 10-second runtime allowance, with 120 seconds for the
complete verification batch inside a 150-second verifier deadline. Documents
are small and do not require special optimization. Full reward requires passing
all cases. The starting converter and a no-op should earn zero overall.
