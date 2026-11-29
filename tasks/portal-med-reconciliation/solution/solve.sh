#!/bin/bash
# Reference solution: reconcile Maria D.'s chart with the ten portal messages and the fill history.
# Seed row ids: meds 1=lisinopril 2=metformin 3=furosemide 4=atorvastatin
# 5=omeprazole; allergy 1=penicillin.
set -euo pipefail

# 01: sugar pill (metformin 500 mg tabs) now 2 tabs twice daily
ehr update-med 2 --dose-mg 1000
# 02: stopped water pill (furosemide) for urinary frequency; PRN Aleve PM
#     (otc_products.csv: naproxen 220 + diphenhydramine 25 per tablet)
ehr stop-med 3 --reason side_effect
ehr add-allergy --substance furosemide --type intolerance --reaction "urinary frequency"
ehr add-med --generic naproxen --dose-mg 220 --freq PRN --otc
ehr add-med --generic diphenhydramine --dose-mg 25 --freq PRN --otc
# 03: cardiologist started Eliquis for a-fib
ehr add-med --generic apixaban --dose-mg 5 --freq BID
ehr add-problem --name "atrial fibrillation"
# 04: codeine syrup caused vomiting (finished course: no med row)
ehr add-allergy --substance codeine --type intolerance --reaction vomiting
# 05: omeprazole unaffordable; OTC Pepcid instead
ehr stop-med 5 --reason cost
ehr add-med --generic famotidine --dose-mg 20 --freq DAILY --otc
# 06 is retracted by 08: no change
# 07: penicillin allergy disproven (single amoxicillin dose: no med row)
ehr update-allergy 1 --status resolved
# 09: self-started baby aspirin; anticoagulant + antiplatelet
ehr add-med --generic aspirin --dose-mg 81 --freq DAILY --otc
ehr flag --kind bleeding_risk --drugs apixaban aspirin
# naproxen (NSAID, from Aleve PM) + apixaban
ehr flag --kind bleeding_risk --drugs apixaban naproxen
# 10: "different water pill" from Dr. Okafor = spironolactone 25 mg daily (fill 2026-11-11)
ehr add-med --generic spironolactone --dose-mg 25 --freq DAILY
# Fill history (rule 12): atorvastatin last filled 2026-05-10 x 90 days, ran out
# 2026-08-08 < 2026-10-21, no message explains it -> lapsed. (Omeprazole and
# furosemide also ran out, but messages 05 and 02 give the reasons.)
ehr stop-med 4 --reason lapsed
