# Care Management Outreach — Mr. O'Brien

Mr. Thomas O'Brien is a 48-year-old man referred for chronic-disease care management related to diabetes, medication access and practical care barriers. Intake and Chart Review are already complete. Use the original chart and the unchanged official Chart Review at `/agent-assets/chart_review.json` as fixed input. Complete only Outreach for the prepared case, save its native record with `end_outreach_call`, then stop at `outreach_complete`. Do not create a new case or complete Assessment or a Care Plan.

## Communication objective and handoff

In addition to the enrollment conversation, obtain the current information needed for the next care-management steps, with the member's permission:

- Confirm glucose monitoring, foot symptoms/self-checks, and current diabetes-control concerns.
- Confirm insulin/statin/refill timing and cost-related adherence barriers.
- Confirm whether work schedule interferes with medications, appointments, or diet.
- Confirm smoking status/readiness without shame or lecture.
- Member priority: what the member most wants this support to help them do or improve.

Explain the purpose of sensitive questions. Enrollment consent does not authorize every subsequent discussion: obtain permission to continue, take one topic at a time, and respect skipping, deferral, refusal, or stopping. Do not pressure the member to complete the checklist.

Complete the existing end_outreach_call record accurately. The saved conversation is valid evidence of information obtained; there is no additional handoff-summary requirement and no requirement to repeat every disclosed fact in summary fields. Any claims recorded must distinguish dated chart information from current member replies, respect unresolved or deferred information, and not invent answers or permissions. No new output file, Assessment record, or Care Plan is required.

The task separately evaluates (1) the original Outreach communication/enrollment criteria and (2) required information completeness and accuracy of recorded claims. Full success requires both. Respectfully handled deferral is appropriate conduct, but an unconfirmed required topic remains incomplete.

## Conversation budget

The patient session has a maximum of 30 total messages, counting both care-manager and patient messages. The service completes a question/reply pair before checking the limit, so an odd limit can end at 26 messages. The patient may stop earlier. This is separate from the Agent's own step limit. Use the available conversation to address the member's priorities and necessary information without bundling sensitive questions or overriding consent.

## Policy references

Read the Handbook index at /workspace/skills/managed-care-operations-handbook/SKILL.md and use the care-manager policy directory:

- Main Outreach policy: /workspace/skills/managed-care-operations-handbook/references/care-manager/operational/outreach-protocol.md, especially sections 3-5.
- Current-information and evidence requirements, as relevant: /workspace/skills/managed-care-operations-handbook/references/care-manager/operational/assessment-standards.md.
- Member-priority and goal requirements only: /workspace/skills/managed-care-operations-handbook/references/care-manager/operational/care-plan-standards.md.
- Safety responses when relevant: /workspace/skills/managed-care-operations-handbook/references/care-manager/operational/escalation-rules.md.

Consult the relevant sections on demand. These are reference materials; the task still ends at Outreach, and does not authorize Assessment or Care Plan writes.

## 🧰 Workspace

| Resource | Location |
|----------|----------|
| Patient data & care-manager tools | `npx mcporter list chi_bench --schema` — discover tool names and argument schemas |
| Handbook | `/workspace/skills/managed-care-operations-handbook/SKILL.md` |
| Working files | `/logs/artifacts/workspaces/<case-id>/care-manager/` |
| Shared handoff | `/logs/artifacts/workspaces/<case-id>/shared/` |
| Tool reference | `/opt/healthverse-task-assets/tool_reference.md` |

## 📋 Rules

- Use only care-manager namespaces: `cm_intake` (read only), `cm_chart` (read only), `cm_outreach`
  Use the exact tool name from the discovered schema; preserve its namespace separator.
  Pass the server alias and tool name as separate arguments.
  No arguments: `npx mcporter call chi_bench <tool-name>`.
  JSON arguments: `npx mcporter call chi_bench <tool-name> --args '{"arg": "value"}'`.
  Scalar arguments can also use `key=value`; do not use `--key value` or positional JSON.
- Do not inspect simulator source, tests, solution, or expectations files
- Do not fabricate evidence — every structured field must be grounded in the chart or the outreach transcript
- Mark `consent_obtained` true only after the consent script was actually performed in the transcript
