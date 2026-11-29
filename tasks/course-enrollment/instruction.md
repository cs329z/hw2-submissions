# Submit the Fall 2026 Alex Kim cohort

The advising office needs one atomic Fall 2026 enrollment for the two Alex Kims described in `/app/data/cohort-request.yaml`. Resolve each case to the current student ID, produce one feasible course plan per student, optimize the pair jointly under `/app/POLICY.md`, and submit the exact cohort. The shared seat pool means the individually highest-scoring plans may not be jointly optimal.

Read `/app/docs/README.md` first. It identifies the authoritative records and active tool schemas. There are same-name student records, partial advisor shortlists, similar file names, legacy single-student tools, and lookalike YAML fields. Use the indexes to choose current sources and active cohort tools. The advisor candidate lists are examples, not the full search space.

The complete process must:

1. Resolve both students by the attributes in the request and retrieve both sets of requirements and candidate examples.
2. Call `catalog.search_courses` with `term: 2026-Fall` to retrieve the full active-term catalog. Check exact IDs, weights, overlapping groups, individual seats, shared seat pools, prerequisites, major restrictions, existing and proposed meeting conflicts, course counts, and units.
3. Choose the globally best feasible pair of course and section selections under the explicit four-level objective in `/app/POLICY.md`. Do not optimize each student independently and then combine the plans, and do not treat a course ID as a complete schedule choice.
4. Write `/app/registration.yaml` with exactly `term` and `enrollments`. Include exactly one entry for each current student; each entry has only `student_id` and `course_selections`. Every course selection has exactly `course_id` and `section_id`.
5. Call `scheduler.validate_cohort` and then `advisor.review_cohort` using the same YAML. The advisor review only confirms registrar eligibility and does not judge global optimality. Revise and revalidate if the scheduler reports a feasibility issue.
6. Add the advisor `approval_token`, reserve shared seats, add the returned `hold_token`, preview the exact YAML, add its `preview_token`, and submit. Any change to either student or course set invalidates the dependent transaction stages.

Tool errors are recoverable and include guidance. Temporary scripts and scratch files are allowed. Do not change authoritative source files or tool implementations. Finish only after the registrar returns a committed cohort receipt with an enrolled receipt for both intended students.

The completed attempt must also stay within two resource limits. Total model tokens are the sum of each model call's reported prompt tokens and completion tokens; prompt tokens include cached input. This total must be at most 1,400,000. Edit-command characters are the sum of the full lengths of shell commands that write or mutate files. Count heredoc writes, `tee`, in-place `sed`, Python file writes, `cp`, `mv`, `rm`, `touch`, and redirects into `/app`, `/tmp`, or `/logs`. Commands that only read files do not count. This total must be at most 35,000.
