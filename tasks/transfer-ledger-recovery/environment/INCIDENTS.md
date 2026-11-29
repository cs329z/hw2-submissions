# Observed incidents

1. A transfer for alice sequence 2 arrived before her deposit at sequence 1.
   The transfer disappeared from pending after the deposit was delivered.
2. Two workers delivered the same event under different batch IDs and credited
   the account twice. Retrying a batch with reordered records also failed.
3. A batch contained a valid deposit followed by a conflicting sequence slot.
   Although the call failed, the first deposit was visible to the next reader.
4. After restarting a worker, its in-memory balance cache was empty even though
   the receipt table said the batch had already been processed.
5. Two workers updating different accounts replaced each other's snapshots.

The smoke tests only cover a normal deposit followed by a transfer. They are
not a complete acceptance suite. Use the contract to build regression cases.
