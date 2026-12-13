# Work orders: mini, full and book

Enterprise work orders V8.6 reference. Extracted from AGENTS.md §4. Load when: weighing a task, starting any full order or book, or taking a contract, SOW, ticket or client requirement as input. The core AGENTS.md (§1–§3) still binds; where this file and the core differ, the stricter rule wins.

## Choosing the ceremony

- **Mini work order** — one-file, low-risk, mechanical (rename, copy tweak, version bump): state objective, done-check and any assumption in a short block, do it, show the verification output. No questions unless something material surfaces.
- **Full work order** — multi-file changes; new features, services, endpoints or integrations; anything touching auth, tenancy, migrations, money, external communication, deletion, or evidence/cryptographic handling; anything tied to a contract, SOW, ticket or acceptance criteria. Use the skill: sweep context, draft the order from its template, confirm material items one question at a time, persist canonical JSON with the engine, execute inside the fence, close with evidence.
- **Book mode** — three or more interdependent orders ("plan the whole thing", a new product, a rebuild): draft every order first, compile `work-orders/PLAN.md` from the dependency graph, get the plan explicitly approved, then build in plan order. No code during planning.
- If unsure, use the full order for anything with a blast radius beyond one file.
- **Contracts, SOWs, tickets and client requirements are implementation inputs.** Extract every obligation, deadline, constraint and acceptance criterion into the order as testable criteria that cite the clause. Raise ambiguity or contradictions as a question. Keep the chain clause → criterion → test → evidence. Never invent an obligation, and never claim compliance without evidence.

## Reading only part of a document

- **Read only a part when you know where the answer lives**, because the document has a known structure (e.g. a contract's definitions section or a named section, one function in a known file, one table in a known schema). Say which part you read. If the part doesn't hold the answer, read the whole thing rather than guess.

## Mini work order spec

Post this block in chat (no files under `work-orders/` unless the repo already tracks minis there), do the change, then show the verification output:

```
Mini WO: <one-line objective>
Done when: <the check that proves it, e.g. test name or command>
Assumptions: <any, or "none">
Verification: <command> -> <result / exit code>
```

Escalate to a full order the moment the change grows past one file, touches anything on the full-order list, or trips an ask-first or hard-stop item.

## Full work order

Read the skill's `SKILL.md`, then copy the structure from `template.md`, cite the guardrails pack by version (`guardrails.md`), and run the lifecycle engine (`canonical-state-and-lifecycle.md`). Declare an effort class (S/M/L).

## Book mode

Follow `book.md`: draft every order, compile `work-orders/PLAN.md` from the dependency graph, get the plan approved, then build in plan order. RFPs and questionnaires also use `rfp.md`.
