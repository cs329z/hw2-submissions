# Which cookie boxes should each store pull?

A supplier has recalled a lot of chocolate chips. The chips went into several bakes and gift assortments. Some ingredient labels came off their totes, and some store receiving tags lost their link to the original shipping cases. Stores can still identify each local tag and count its remaining boxes.

Quality staff also filed dated readings from samples taken at individual shop counters. Later sales can change what remains on the tag.

Use the packing, movement, sales, scans and quality records to tell staff which finished lots and which local receiving tags to pull. Report the largest possible affected quantity of each lot at each store, and the smallest and largest total numbers of truly affected boxes the evidence permits at that store.

On selected notices the bakery can inspect two totes. Choose the first tote, then choose the second according to what the first inspection reveals. Find the plan that leaves the fewest boxes on precautionary hold in the worst case.

Implement a reusable Python program at /app/recall.py. Run `python /app/recall.py /app/incident /app/pull-list.json` and leave the public pull list there. The same program must handle other incident directories with the same documented format. Read /app/HANDBOOK.md for the bakery's stockroom rules, file formats and output. All inputs are local text files. Preserve them.
