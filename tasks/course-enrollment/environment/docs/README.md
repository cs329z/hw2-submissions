# Cohort registration workspace

Start with `records-index.yaml` for authoritative source paths and `tool-index.yaml` for the only accepted active tool names and schemas. The batch request identifies two current advisees with the same display name. Current directory records, requirements, candidate examples, and course inventory are separate sources. Several files and schemas have similar names; use the indexes, not filename guesses. The advisor plans are incomplete examples.

Tools are called with `campus tools list`, `campus tools describe TOOL_NAME`, and `campus call TOOL_NAME --json JSON_OBJECT`. Use `catalog.search_courses` with the active term to retrieve the current offerings; the on-disk examples are not a substitute for the catalog search. Cohort tools read a YAML file named in the `request_file` argument. The advisor review confirms registrar eligibility only; it does not compare cohort plans. Tool failures record actionable guidance; fix the request and retry.
