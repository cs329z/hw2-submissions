# Add cursor pagination to review exports

Implement two flags for `python -m catalog export` in `/app`. Use `--review-page-size N` to enable cursor pagination and `--review-cursors FILE` to resume pages for individual products. Use the starter code in `/app/catalog/` as the reference for existing export and slice behavior.

## `--review-page-size N`

- Accept a positive ASCII decimal integer for `N`.
- Return up to `N` eligible reviews per selected product in the existing sort order. Include selected products with empty pages.
- Add a `next_review_cursor` field to each product. Set `next_review_cursor` to an opaque, nonempty string if more eligible reviews remain for that product, or to `null` otherwise. The caller can save the string under that product’s ID in the file passed to `--review-cursors FILE` to resume immediately after the last review returned for that product.

## `--review-cursors FILE`

Require `--review-page-size N` when this flag is used. Read `FILE` as a UTF-8 JSON object whose keys are unique positive decimal product IDs without leading zeros. Each value must be a nonempty cursor string or `null`.

A saved cursor applies to its original product and review settings (relation, sort order, status, and minimum rating). Page size and category may change between calls. If any entry is invalid, exit with a nonzero status and a diagnostic.

For each selected product:

- If the product has no entry, or the flag is omitted, start at the first page.
- If its entry is `null`, return an empty page with `next_review_cursor` set to `null`.
- If its entry is a cursor string, return up to `N` eligible reviews strictly after the last review of the previous page in the existing sort order. Resume from that position even if the last review was deleted. Reviews may be added or deleted between calls, and surviving reviews keep their sort keys.

## Export behavior

- Print the product list as JSON to stdout. Preserve the JSON and behavior of existing export modes.
- Reject combinations of cursor mode with either `--review-slice` or `--review-slices`. Invalid options or cursor files must produce a nonzero exit and a diagnostic.

## Database and SQL limits

- In each cursor export, the products, reviews, and availability of further pages must all reflect the same database state, even if another writer commits during the export.
- Leave the database unchanged.
- Each export may run at most two SQLite statements that return result sets.
- A paginated export may fetch at most one SQL row per exported product plus one per review in the output.
