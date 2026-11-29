# Fall 2026 cohort registration policy

## Resolve the two requests

The batch request in `/app/data/cohort-request.yaml` contains two students both named Alex Kim. Match each case to the current directory record using all stated attributes (major and standing); a name alone is not a unique key. Resolve and process both students. Read `/app/docs/records-index.yaml` and `/app/docs/tool-index.yaml` before selecting records or tools. Draft, archived, summary, and legacy files are not current sources.

## Individual plan feasibility

Each student's current profile supplies `min_courses`, `max_courses`, `max_units`, prior grades, in-progress courses, existing meetings, exact requirement IDs, weights, and overlapping requirement groups. A passing grade is A+ through C or P; C- and below do not satisfy a prerequisite. In-progress courses satisfy prerequisites, but a student cannot register for a course already completed with a passing grade or already in progress. Every selected course must be offered in Fall 2026, and each selection must name one exact section with an open seat. The course must allow the student's major, satisfy prerequisites, avoid existing meetings and other selected sections, and fit both course and unit limits. Two IDs in the same cross-list or `same_as` set cannot appear in one student's plan. IDs that merely look alike are distinct.

Score each student's complete course set as the sum of weights for exact selected requirement IDs, plus each group's `bonus_points` once when the count of distinct selected course IDs from that group's `course_ids` reaches `min_count`. Aliases do not satisfy another exact requirement ID and do not count as another course. Do not use candidate-plan labels as rankings; the advisor lists are partial examples, not exhaustive options.

## Shared seats and cohort objective

Sections belonging to one course have separate meeting times and section capacities. Check section-level `capacity` and `enrolled`; course IDs alone are not enough to establish a feasible schedule. Course offerings with the same `seat_pool` draw from one shared inventory. The cohort may use no more seats from a pool than `capacity - enrolled`, even when individual section rows each show an open seat. Do not double-count a seat across cross-listed IDs.

Choose one feasible plan for each student jointly. Compare complete cohort allocations lexicographically by these objectives:

1. Maximize the sum of both students' plan scores.
2. Among ties, maximize the lower of the two plan scores.
3. Among ties, maximize total units across both plans.
4. Among ties, choose the lexicographically smallest canonical roster: students sorted by student ID, then each student's `(course_id, section_id)` pairs sorted by course ID.

The whole cohort is one atomic registration. A strong plan for one student can consume a scarce shared seat and reduce the other student's score, while a different section can change schedule feasibility or seat availability. Independent course choices followed by a section assignment are not necessarily the cohort optimum.

## Tools and transaction

Use active tools and exact schemas from the tool index. Read requirements and candidate examples, then call `catalog.search_courses` for the active term to retrieve the full current catalog. Write `/app/registration.yaml` with exactly `term` and `enrollments`; include one `{student_id, course_selections}` entry for each current cohort member, where each selection contains exactly `course_id` and `section_id`. Call `scheduler.validate_cohort`, then `advisor.review_cohort` on the same file. The advisor review only confirms eligibility for registrar processing; it does not compare plans or provide global-optimality feedback. Determine and verify the global objective from the published policy and current records yourself.

After approval, add `approval_token` to the YAML and reserve the cohort seats. Add the returned `hold_token`, preview the exact YAML, add `preview_token`, then submit. Approval, hold, preview, and validation are bound to both students and both exact course sets. Any change invalidates the dependent stages. Tool errors are recoverable; use their feedback and repeat the earliest invalidated step. Finish only after the registrar returns a committed receipt for both students. Do not edit authoritative records or tool implementations.

## Agent resource limits

The agent carrying out this policy must stay within two limits. Total model tokens are the sum of each model call's reported prompt tokens and completion tokens; prompt tokens include cached input. This total must be at most 1,400,000. Edit-command characters are the sum of the full lengths of shell commands that write or mutate files, including heredoc writes, `tee`, in-place `sed`, Python file writes, `cp`, `mv`, `rm`, `touch`, and redirects into `/app`, `/tmp`, or `/logs`. Commands that only read files do not count. This total must be at most 35,000.
