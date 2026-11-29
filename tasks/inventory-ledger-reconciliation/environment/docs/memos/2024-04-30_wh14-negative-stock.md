# Policy memo: WH-14 moves to negative-stock accounting

Date: 2024-04-30 · From: Finance Systems · Applies to: **WH-14 only**

Effective **2024-05-01 00:00 UTC**, a void is never rejected for making stock at
WH-14 negative: it is applied and the quantity may go below zero. (Voids are still
rejected if they would make another location negative, and every other void rule
still applies. Transfers out of WH-14 still need enough stock.)

While a WH-14 quantity is not positive, shipments from it ship nothing (the whole
order is backordered) and backorders there are not filled. Receipts and other
increases add to the quantity as usual; backorders are filled only from a positive
quantity. Negative quantities do not appear in `final_stock.csv`.
