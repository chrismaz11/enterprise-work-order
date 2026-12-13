# RFP mode — answer everything the RFP asks, provably

RFP mode is a variant entry into book mode for when the intent source is a request for proposal, RFQ, tender, or security questionnaire the user must respond to. The prize logic is different from a normal build: procurement scores completeness and compliance before it ever scores quality, and a submission that misses a mandatory requirement or violates the mandated format is eliminated unread. So the book law applies with teeth — **enumerate every requirement first; a missed one is a lost bid** — and one more law joins it: **every claim in the response becomes a contractual obligation if you win.** Nothing gets claimed that isn't either already true (with evidence) or backed by a work order that will make it true.

## R1 — Extract the requirements register

Parse the entire RFP into a numbered register before drafting anything. Capture, with the RFP's own reference numbers:

- Every deliverable and requirement, classified **mandatory** ("shall", "must") vs **desirable** ("should", "may") — the words matter; procurement reads them as law.
- **Submission mechanics**: deadline, format, mandated section order, page limits, required forms/certifications, Q&A window. These are pass/fail gates on the response itself.
- **Evaluation criteria and weights** — they tell you where to invest.
- Contractual terms (SLAs, liability, IP, data residency) → flagged into the **contract-bindings register** as *prospective* bindings.

The register is complete when every numbered line of the RFP maps to a register row or an explicit "no requirement in this section." Show the count.

## R2 — Coverage decision per requirement (the honesty gate)

Mark each row: **Comply — exists** (with evidence: feature, doc, test), **Comply — will build** (backed by a specific work order), **Partial** (with the honest boundary and approach), **Alternative** (meets the intent a different way — say so plainly), or **Cannot meet**. Never bluff a Cannot-meet into a Comply; a false claim here is a contract breach later and exactly the failure this method exists to prevent.

Then pause for the **bid/no-bid checkpoint**: present the user the Cannot-meets, the Partials, the deadline math, and the build cost implied by the will-build set. Bidding is a business decision; it is theirs.

## R3 — Compile the book

Will-build requirements become work orders (many-to-one is normal); the compile runs exactly as book.md defines, with two RFP-specific inputs: the **submission deadline is the dominant deadline-pull** (work orders that back mandatory requirements sequence ahead of desirables), and evaluation weights break sequencing ties. Traceability is bidirectional: every requirement row cites its backing order or evidence; every order lists the RFP refs it satisfies.

## R4 — Generate the response package

Written to `work-orders/rfp/` alongside the book:

1. **Compliance matrix** — the crown jewel, one row per register entry: RFP ref → requirement → response status (Comply / Partial / Alternative / Exception) → where it is answered in the proposal → backing evidence or WO id. 100% of the register appears; no silent omissions. This is the artifact evaluators actually score.
2. **The proposal document** — structured in the RFP's mandated section order and format, not yours. Substance drawn from the register and book; claims phrased at the strength their backing supports ("in production today" vs "delivered by milestone 2"), each traceable to the matrix.
3. **Assumptions & clarification questions** — everything ambiguous in the RFP, ready for the Q&A window, instead of silently guessed.
4. **Pricing placeholder** — cost structure scaffolded, numbers left blank. Pricing is a human decision; never invent it.

## R5 — Human gates, and what happens after

Three things are always the user's: **bid/no-bid** (end of R2), **pricing**, and **submission itself** — sending the response is an external communication, a guardrails hard stop, without exception. If the bid wins: the RFP and the submitted response graduate into the contract-bindings register as live obligations, and the will-build orders inherit the contract's dates — the response you wrote becomes the plan you execute, with the traceability already in place.

*Status note: RFP mode is designed to the same standard as the tested modes but has not yet been exercised in a graded evaluation — validate on a fixture or the first real RFP, and treat its first run as calibration.*
