# RC001 R5.1 — Response Acquisition and Pre-Reveal Sealing

R5.1 records exact raw model responses and seals them before any R4 target reveal.

The acquisition ledger starts with every case in `pending` state. A response is
recorded from a file, timestamped in UTC, and cannot be overwritten. Sealing is
refused until every execution case has exactly one completed response.

Parsing is strict and observational only. A malformed response is preserved exactly
and marked `unparsed`; R5.1 never repairs a scientific answer.

The sealed bundle contains raw responses, parsed response metadata, cryptographic
hashes, continuous seal sequence numbers, and an explicit `target_revealed: false`
contract.
