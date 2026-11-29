# Policy memo: ship complete orders only

Date: 2024-03-28 · From: Logistics · Applies to: all locations

To cut split-shipment costs, effective **2024-04-01 00:00 UTC** a shipment that asks
for more units than are in stock ships **nothing** when it is processed: the full
ordered quantity becomes a backorder, and the units in stock stay in stock. A
shipment that can be filled completely ships as before.

This only changes what happens when the shipment is processed. When a later
transaction adds units, waiting backorders are filled exactly as in the manual —
from the whole quantity then in stock, and partially if there is not enough.
