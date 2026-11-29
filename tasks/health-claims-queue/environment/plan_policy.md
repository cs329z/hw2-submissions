# Northwind Health Plan: Claims Adjudication Manual (Plan Year 2026)

This manual defines how claims under the **Northwind Silver PPO** plan are adjudicated.
It is used by claims processors working the **exception queue**: claims the automated
system could not decide on its own. Apply it exactly as written. All providers in the
claims system are in-network.

Some information is not stored in the claims database. It arrives as letters and notices,
filed in `/app/inbox/`:

- **prior authorization letters** from Utilization Management;
- **eligibility notices** from Membership;
- **fee schedule updates** from Provider Contracting.

Read them. They are the only record of who is authorized for what, whose coverage
started late or has ended, and which allowed amounts have changed. Letters are written for
providers, not for the claims system: they identify services by CPT code and/or a clinical
description (the fee schedule lists each service code's CPT code), providers by name, and
members by member ID or by name and date of birth. Some letters are routine notices that do
not affect any claim.

## 1. Claims and claim lines

A **claim** is one bill from one provider for one member and one date of service. It has
one or more **service lines**, each with its own service code, billed amount, and, on some
lines, a CPT **modifier** (see section 4). Each line
is adjudicated separately: approved with its own cost-sharing amounts, or denied with its
own reason. The rules in this manual apply line by line unless they say otherwise.

## 2. Plan parameters and running totals

| Parameter | Amount |
| --- | --- |
| Annual deductible, per member | $1,000.00 |
| Annual deductible, per family | $2,000.00 |
| Annual out-of-pocket maximum, per member | $3,000.00 |
| Annual out-of-pocket maximum, per family | $6,000.00 |
| Timely filing limit | 90 days after the date of service |

The plan year is the calendar year (January 1 to December 31, 2026). Each member has two
running totals for the plan year:

- **Deductible met:** total deductible amounts the member has paid.
- **Out-of-pocket spent:** total of all deductible, copay, and coinsurance amounts the
  member has paid.

Members with **family coverage** (see `claims members`; family members share a family ID)
also share two **family running totals**: the sums of those amounts across every member of
the family. The family limits are *embedded*: a member's deductible is satisfied when
either their own deductible met reaches $1,000.00 or the family's reaches $2,000.00,
whichever comes first, and the same holds for the out-of-pocket maximum ($3,000.00 per
member, $6,000.00 per family). Members with individual coverage have only their own
totals.

Copays, coinsurance rates, and visit limits are in the schedule of benefits (section 6).

## 3. Processing order

Claims change the running totals and the visit counts, so order matters. Process pending
claims in order of **date of service** (earliest first). Break ties by **date submitted**
(earliest first), then by **claim ID** (lowest first). Within a claim, process lines in
line-number order. Each line is adjudicated using the running totals and counts as they
stand after every earlier approved line in this order, including lines already processed
before today (history claims, shown in each member's claim history). Corrected claims
(section 9) can change history claims, and the order above applies to them too.

## 4. Denial checks

Before paying a line, check the following, in this order. Deny the line with the first
reason that applies. `NOT_ELIGIBLE` and `LATE_FILING` concern the whole claim, so when one
applies, every line of the claim is denied with it.

1. **`NOT_ELIGIBLE`:** the member was not covered on the date of service. Every member is
   covered for the whole plan year unless an eligibility notice says their coverage started
   after January 1 or ended before December 31.
2. **`LATE_FILING`:** the claim was submitted more than 90 days after the date of service
   (submitted date minus service date is greater than 90 days; exactly 90 days is on time).
3. **`DUPLICATE`:** an **approved** line already exists for the same member, provider,
   service code, and date of service, on any claim. This includes lines approved earlier
   in the processing order of this queue, not only lines in history.
4. **`BUNDLED`** (global surgical package): payment for a procedure includes the office
   visits (`OV-NEW`, `OV-EST`) by the same provider for the same member during the
   procedure's **global period**:

   | Procedure | Global period |
   | --- | --- |
   | `SURG-ARTHRO` (major surgery, 90-day global) | the day before surgery, the day of surgery, and the 90 days after it |
   | `INJ-JOINT`, `INFUSION` (minor procedures, 0-day global) | the day of the procedure |

   A visit in the global period of an approved procedure line is denied `BUNDLED`, unless
   a modifier on the visit line releases it:
   - **Modifier 25** (significant, separately identifiable visit): releases a visit on
     the same day as a minor procedure.
   - **Modifier 57** (decision for surgery): releases a visit on the day before or the day
     of a major surgery.

   A modifier releases the visit only in the situation described for it; otherwise the
   visit is bundled as if it had no modifier. A procedure line counts only if it is
   approved, either already or when you process it in this queue; a procedure line that
   is denied or void has no global period. Telehealth visits are never bundled.
5. **`NO_PRIOR_AUTH`:** the service code requires prior authorization (see the fee
   schedule) and the member has no approved prior authorization that covers this line.
   An authorization covers a line only if all of the following hold:
   - the letter approves that service for that member (a request that was not approved
     authorizes nothing, and a denial upheld on appeal stays denied). Match members by
     member ID, or by name **and** date of birth;
   - the claim's provider is the servicing provider the letter names (an authorization
     does not transfer to a different provider or facility);
   - the date of service is within the authorized dates (start and end dates inclusive);
   - if the letter approves a limited number of services (for example, "three sessions"),
     fewer than that many approved lines (history included) have already used the
     authorization, counting in processing order. Denied and void lines do not use it.
     When a letter approves fewer services than were requested, the number approved is the
     limit. A letter that states no number has no limit.

   If several letters concern the same authorization number (amendments, extensions,
   duplicate copies), the most recent letter governs for anything it changes.
6. **`BENEFIT_LIMIT`:** the service is over a limit in the schedule of benefits
   (section 6). Count the member's approved lines for that service in the plan year,
   history included, that come earlier in processing order. Denied and void lines do not
   count.

A denied line pays nothing: plan pays $0.00, and the member owes $0.00 (the provider
absorbs administrative denials). Denied lines do not change the running totals.

## 5. Payment basis

The **payment basis** of an approved line is the **lesser** of the provider's billed amount
and the plan's allowed amount for that service code on the date of service. Allowed amounts
come from the fee schedule in the claims system, unless a fee schedule update notice
changes them for that date of service. All cost sharing is computed on the payment basis.

## 6. Schedule of benefits

| Benefit | Service codes | Member pays | Limits and conditions |
| --- | --- | --- | --- |
| Preventive exam | `PV-ANNUAL` | $0 | 1 per plan year |
| Screening mammogram | `PV-MAMMO` | $0 | Member age 40 or older on the date of service. Under 40, it is paid as a diagnostic service (row below) |
| Diagnostic lab and X-ray | `LAB-PANEL`, `XRAY-CHEST` | Deductible, then 20% coinsurance | |
| Office visit | `OV-NEW`, `OV-EST` | $60 copay if the provider's type is `specialist`; $30 copay for any other provider | No deductible |
| Telehealth visit | `OV-TELE` | $0 | |
| Advanced imaging | `CT-ABD`, `MRI-KNEE` | Deductible, then **30%** coinsurance | Prior authorization required |
| Physical therapy | `PT-SESSION` | Deductible, then 20% coinsurance | 12 visits per plan year |
| Emergency, procedures, and infusion | `ER-VISIT`, `INJ-JOINT`, `SURG-ARTHRO`, `INFUSION` | Deductible, then 20% coinsurance | Prior authorization required for `SURG-ARTHRO` and `INFUSION` |

Provider types are listed by `claims providers`. A member's age is their age in whole years
on the date of service, from the date of birth in the member record.

## 7. Computing cost sharing

For each line, first find:

- the **remaining deductible**: $1,000.00 minus the member's deductible met, or, for family
  coverage, the smaller of that and $2,000.00 minus the family's deductible met (never
  below $0.00);
- the **remaining out-of-pocket amount**: $3,000.00 minus the member's out-of-pocket spent,
  or, for family coverage, the smaller of that and $6,000.00 minus the family's
  out-of-pocket spent (never below $0.00).

**$0 services** (preventive exam, a mammogram at age 40 or older, telehealth): the member
pays nothing (deductible, copay, and coinsurance all $0.00), the plan pays the full payment
basis, and the running totals do not change.

**Copay services** (office visits): the member pays the copay, but never more than the
payment basis and never more than the remaining out-of-pocket amount. Deductible $0.00 and
coinsurance $0.00. The copay counts toward out-of-pocket spent but not toward the
deductible. The plan pays the payment basis minus the copay.

**Deductible-and-coinsurance services** (all other benefits): apply these steps in order.

1. **Deductible:** the member pays the smallest of (a) the payment basis, (b) the remaining
   deductible, and (c) the remaining out-of-pocket amount.
2. **Coinsurance:** on whatever part of the payment basis is left after the deductible, the
   member pays the benefit's coinsurance rate (20% or 30%), rounded to the nearest cent
   (half a cent rounds up), but never more than the out-of-pocket amount still remaining
   after step 1.
3. **Plan pays** the payment basis minus the deductible and coinsurance amounts.

Once the remaining out-of-pocket amount is $0.00, the member pays $0.00 for the rest of the
year and the plan pays the full payment basis.

## 8. Recording a decision

Record each line's decision in the claims system with
`claims adjudicate <claim-id> --line <n>`:

- **Approved:** record the deductible, copay, coinsurance, and plan-pays amounts in dollars
  and cents. The member owes the sum of deductible, copay, and coinsurance. The system
  updates the member's and the family's running totals automatically.
- **Denied:** record the denial reason code (`NOT_ELIGIBLE`, `LATE_FILING`, `DUPLICATE`,
  `BUNDLED`, `NO_PRIOR_AUTH`, or `BENEFIT_LIMIT`). Amounts are recorded as $0.00
  automatically.

If you record a decision by mistake, `claims reopen <claim-id> --line <n>` returns the line
to pending and reverses its effect on the running totals.

## 9. Corrected claims

A provider may send a **corrected claim** (claim type `corrected`) to replace a claim it
sent earlier. The claim it replaces is shown in its `replaces` field and may be a pending
claim or an already-approved history claim. For each corrected claim:

1. **Void the replaced claim** with `claims void <claim-id>`, which voids all of its lines.
   A void line pays nothing, the member owes nothing, and it does not count toward the
   running totals, as an approved line for duplicate checks, against a prior
   authorization, or against a benefit limit. A replaced claim that is still pending is
   voided, not adjudicated. Void it even if the corrected claim is denied.
2. **Adjudicate the corrected claim** like any other pending claim, in its place in the
   processing order (section 3), with all denial checks.
3. **Re-adjudicate later history lines.** Voiding a claim changes the running totals, so
   every approved history line with a date of service after the replaced claim's must be
   recalculated, for the same member and, for family coverage, for every member of the
   family. Reopen each such line (`claims reopen <claim-id> --line <n>`) and record its
   deductible, copay, coinsurance, and plan-pays amounts again under this manual, computed
   with the corrected running totals in processing order. Re-adjudicated history lines are
   not re-checked for denials; only their cost sharing is recalculated.

Do not change any other history line.
