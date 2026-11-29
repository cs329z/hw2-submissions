# Clinic chart reconciliation policy

These rules govern how patient-portal messages and the pharmacy's fill
history are reflected in the chart (`/app/chart.db`). Apply all of them.
Where a message is unclear about the patient's medicines, look the drug up in
`/app/formulary.csv` or `/app/otc_products.csv` (or run `ehr lookup <name>`),
and check the fill history (`ehr fills`).

## Medications

1. **The medication list shows what the patient is actually taking now**,
   whether prescribed or bought over the counter, including medicines taken
   only as needed. Mark medicines the patient bought without a prescription
   as over-the-counter (`otc`).
2. **Never delete a medication row.** When the patient has stopped a
   medicine that is on the chart, set its status to `discontinued` and record
   why:
   - `cost` — the patient stopped because of price or affordability;
   - `side_effect` — the patient stopped because of an unwanted effect;
   - `prescriber` — a clinician told the patient to stop it;
   - `lapsed` — the fill history shows she stopped getting it (rule 12).
3. **Do not add rows for medicines the patient is no longer taking** and that
   were never on the chart (for example, a short course that is already
   finished, or a single dose given at an appointment).
4. **Doses are recorded in mg per administration.** If the patient reports a
   number of tablets, multiply by the tablet strength already on the chart
   (or stated in the message or the fill history). Frequencies use these codes:
   `DAILY` (once a day), `BID` (twice a day), `TID` (three times a day),
   `QHS` (at bedtime), `PRN` (only as needed). When the dose or frequency
   of a medicine on the chart changes, edit the existing row; the chart keeps
   one row per medicine.
5. **Use the generic name** from the formulary, not the brand or nickname.

## Allergies and intolerances

6. **Every adverse reaction the patient attributes to a drug gets an entry**
   in the allergy list, even if the drug was also stopped:
   - type `allergy` for an immune reaction: rash, hives, itching, swelling,
     trouble breathing, or anaphylaxis;
   - type `intolerance` for any other unwanted effect (for example nausea,
     vomiting, dizziness, cough, needing to urinate often).

   Record the substance by its generic name from the formulary (for example
   `codeine`, not "cough syrup").
7. **Never delete an allergy row.** If testing shows the patient is not
   allergic after all, set the entry's status to `resolved`.

## Problems

8. When the patient reports that a clinician diagnosed a new condition, add
   it to the problem list using one of these names exactly:
   hypertension, type 2 diabetes, heart failure, hyperlipidemia,
   atrial fibrillation, gerd, chronic kidney disease, asthma, depression,
   hypothyroidism. Make no other changes to the problem list: do not infer
   diagnoses from medicines or symptoms.

## Safety flags

9. Whenever the active medication list contains an **anticoagulant together
   with an antiplatelet drug or an NSAID**, add a `bleeding_risk` flag naming
   the two drugs, one flag for each such pair. Drug classes are listed in the
   formulary's `drug_class` column. Add no other flags.

## Conflicting messages

10. Messages are dated. **When a later message corrects or contradicts an
    earlier one, the later message wins**, and the chart should show no trace
    of the retracted information.
11. **Correcting your own entries.** Rules 2 and 7 ("never delete") apply to
    real changes in the patient's care. If you recorded something that turns
    out to be wrong (for example, information a later message retracts), it
    was entered in error: undo it so the chart looks as if it had never been
    entered. Use `ehr delete-med`, `ehr delete-allergy`, or `ehr delete-flag`
    to remove rows you added in error, and `ehr reactivate-med` to undo a
    mistaken stop. This is the only case where deleting a row is allowed.

## Pharmacy fill history

12. Today is 2026-11-20. The `pharmacy_fills` table (`ehr fills`) lists every
    prescription the patient's pharmacy has dispensed. A prescription
    (non-OTC) medicine on the chart is **lapsed** if the supply from its most
    recent fill ran out more than 30 days before today, that is, if
    `fill_date + days_supply` is earlier than 2026-10-21. Mark a lapsed
    medicine `discontinued` with stop reason `lapsed`, with two exceptions:
    - if a message says why the patient stopped it, use that reason instead
      (rule 2);
    - if a message dated after the supply ran out says she is still taking
      it, leave it active.
13. When a message mentions a new prescription without naming it (for
    example "the new pill Dr. X gave me"), identify it from the fill history,
    and take its dose and frequency from the fill's strength and directions
    unless the message states them.

## Combination over-the-counter products

14. Some over-the-counter products contain several drugs; their ingredients
    are listed in `/app/otc_products.csv` (mg per tablet, capsule, or stated
    unit). Record **one medication row per ingredient** that has an entry in
    the formulary, with dose = ingredient mg × number of units taken. Do not
    record ingredients that are not in the formulary (for example caffeine).
    Rules 1, 4 and 9 apply to each ingredient row.
