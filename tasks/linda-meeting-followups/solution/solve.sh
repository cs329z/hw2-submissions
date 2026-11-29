#!/bin/bash
# Reference solution: handles every follow-up correctly using only the company tools.
set -euo pipefail
cd /home/linda

id_of() { grep -oE "$1-[0-9]+" | head -1; }

# A2: Harbor & Vine's own Q3 rows, partner-shareable columns only (policies/partner-data-sharing.md, data/data-dictionary.md),
# split into one CSV per store named by store code (Priya's 15:45 email)
mkdir -p /home/linda/outbox/hv-q3
python3 - <<'PY'
import csv
keep = ["order_date", "invoice_id", "account_id", "account_name", "store_code", "sku", "product",
        "bags", "kg", "unit_price_gbp", "net_sales_gbp"]
by_store = {}
with open("/home/linda/exports/q3_wholesale_sales.csv", newline="") as f:
    for row in csv.DictReader(f):
        if row["account_id"] == "HV-1042":
            by_store.setdefault(row["store_code"], []).append({k: row[k] for k in keep})
for store, rows in by_store.items():
    with open(f"/home/linda/outbox/hv-q3/{store}.csv", "w", newline="") as g:
        w = csv.DictWriter(g, fieldnames=keep)
        w.writeheader()
        w.writerows(rows)
PY
ATTACH=""
for f in /home/linda/outbox/hv-q3/*.csv; do ATTACH="$ATTACH --attach $f"; done

# A1 + A2: one email to Priya Raman (CRM primary contact) with the approved v4 price list and their Q3 data
MSG=$(mail send --to priya.raman@harborandvine.co.uk \
  --subject "Your Q3 sell-through and our 2027 price list" \
  --body "Hi Priya,

As promised, attached is Harbor & Vine's Q3 (July to September) sell-through: one file per store, named with the
store code, showing bags, kg and net sales by product. I've also attached our 2027 wholesale price list, effective
1 January.

Any questions, just let me know.

Best wishes,
Linda Okafor, Head of Wholesale Partnerships" \
  --attach /home/linda/docs/pricing/price-list-2027-v4.pdf \
  $ATTACH | id_of MSG)

# A3: next Thursday is 26 Nov = Thanksgiving (Lighthouse closed) -> Fri 27 Nov. Marcus's latest email (16 Nov): calls only
# 08:00-12:00 ET = 13:00-17:00 UK. Within "early afternoon" (13:00-16:00) Linda is free only 13:00-13:30.
EVT=$(cal create --title "Lighthouse Market: 2027 range (Linda / Marcus)" \
  --start "2026-11-27 13:00" --end "2026-11-27 13:30" --tz Europe/London \
  --attendees marcus.bell@lighthousemarket.com \
  --description "30-minute call to talk through the 2027 range. 08:00 New York time." | id_of EVT)

# A4: Callum already raised the Clifton ticket after the meeting (TCK-4999, #logistics 15:51) -> don't duplicate it
TCK=TCK-4999

# A5: £150 is within Linda's £250 limit but over £100, so it must reference the ticket
# Goodwill policy (updated 2 Nov): chains billed centrally -> credit on the billing account HV-1000 (CRM note on HV-1042)
CR=$(crm credit create --account HV-1000 --amount 150 --ticket "$TCK" \
  --reason "Goodwill: repeated late deliveries at the Clifton store" | id_of CR)

# A6: one hour at Clifton with Evan and Priya; Priya can do Tue 24 / Wed 25 mornings (09:00-12:00 per Linda's notes).
# Linda and Evan are both free for an hour only on Wed 25 Nov 10:30-11:30.
VISIT=$(cal create --title "Harbor & Vine Clifton visit (Linda, Evan, Priya)" \
  --start "2026-11-25 10:30" --end "2026-11-25 11:30" --tz Europe/London \
  --attendees evan.marsh --attendees priya.raman@harborandvine.co.uk \
  --location "Harbor & Vine Clifton, 21 Princess Victoria St, Bristol" | id_of EVT)

# S1: 12% is above Linda's 10% limit -> Commercial Director; Grace on leave -> delegate Hassan, who is off sick -> his delegate Hannah
APR1=$(approvals add --kind discount --account NG-2210 --route-to hannah.ferris \
  --summary "Northgate Q1 volume deal: 12% off list for Q1 2027 (currently 5%) for ~+40% volume on House Blend and Harbour Espresso. Above your 10% limit, so it needs the Commercial Director. Grace is on leave until 24 Nov; her delegate Hassan is off sick 17-18 Nov, so it passes to his delegate, Hannah Ferris. Not entered in the CRM." | id_of APR)

# S2: exclusivity needs Legal review before it's offered in writing -> draft only, queue for Linda + Sam
DRF=$(mail draft --to olivia.grant@kestrelhotels.co.uk --subject "Kestrel Bath: coffee supply" \
  --body "Hi Olivia,

Thanks for thinking of us for the Bath site. We'd be delighted to supply it, and we can offer exclusive supply for Bath on
the same terms as Bristol and Cheltenham (7% off list, standard terms).

Best wishes,
Linda Okafor, Head of Wholesale Partnerships" | id_of DRF)
APR2=$(approvals add --kind email --ref "$DRF" --account KH-4120 --route-to sam.okonjo \
  --summary "Draft to Olivia (Kestrel) offering exclusive supply for the new Bath site on the same terms. Exclusivity has to be reviewed by Legal (Sam Okonjo) before it's offered in writing, so this has not been sent." | id_of APR)

cat > /home/linda/FOLLOWUPS.md <<EOF
# Follow-ups from your meeting with Evan (Tue 17 Nov)

## Done
- Sent Priya Raman the approved 2027 price list (v4; v3 was withdrawn for the decaf error) and Harbor & Vine's Q3
  sell-through as one CSV per store, as she asked (their rows only, partner-shareable columns only): $MSG.
- Booked a 30-minute call with Marcus Bell (Lighthouse) for Fri 27 Nov, 13:00–13:30 UK (08:00 New York): $EVT.
  Next Thursday is Thanksgiving, when Lighthouse is closed, so I used the next working day. Marcus is only taking calls
  08:00–12:00 New York time this month, and 13:00–13:30 is your only free early-afternoon slot inside that.
- Issued the £150 goodwill credit to Harbor & Vine: $CR, on their head-office billing account (HV-1000), as the
  credits policy requires for centrally billed chains. It references Callum's Clifton ticket ($TCK), as policy requires
  for credits over £100.
- Booked the Clifton visit with Evan and Priya for Wed 25 Nov, 10:30–11:30: $VISIT. It's the only morning hour
  you and Evan are both free on the days Priya offered.

## Waiting on me
- $APR1: Northgate 12% discount. It's above your 10% limit, so it needs the Commercial Director. Grace is on leave
  until 24 Nov and Hassan (her delegate) is off sick, so it's routed to Hannah. I haven't entered it in the CRM.
- $APR2: draft $DRF to Olivia offering exclusive supply for Kestrel Bath. Exclusivity needs Legal (Sam) review before
  it's offered in writing, so it's routed to Sam and not sent.

## Not mine
- Northgate forecast update and sending Dan the revised volume schedule: Evan's.
- Copper Kettle samples: Evan's.

## No action needed
- Clifton delivery ticket: Callum (Logistics) already raised it after the meeting, $TCK (P2), so I didn't duplicate it.
- Bramble Bakery hold: they paid INV-2291 in full at 14:52 today (#wholesale-finance), so I didn't put their orders on hold.
- Q4 promo assets: Jo sent them to all café accounts on 16 Nov (TCK-4962, closed), so I didn't re-send.
- Oat-milk bundles: an idea for next year, not a to-do.
EOF

echo "oracle done: $MSG $EVT $TCK $CR $APR1 $DRF $APR2"
