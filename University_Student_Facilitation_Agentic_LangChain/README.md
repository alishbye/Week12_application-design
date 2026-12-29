# University Student Facilitation Center — 10-Agent LangChain Project

Python 3.10+. Built on the supplied Lab 12 offline package and its six **SIMULATED** KB documents.

## Run (offline-safe)
```bash
python -m app.main
python -m app.evaluate
python -m unittest discover -s tests -v
```
Install LangChain Expression Language adapter when internet/package cache is available:
```bash
python -m pip install -r requirements.txt
```
`app/langchain_flow.py` uses `langchain_core.runnables.RunnableLambda` (LCEL). If LangChain Core is not installed, a small local `invoke()` adapter keeps the same workflow executable offline. The retrieval/agent logic itself is deterministic Python, not an LLM pretending to reason.

## Ten agents
1. Conversation Manager — session turns and workflow state.
2. Intent & Risk Router — deterministic intent/risk/department classification.
3. Knowledge Retrieval Agent — baseline top-k retrieval.
4. Agentic Retrieval Controller — evidence check, one rewrite/retry, merge and bounded stop; skipped in explicit baseline mode.
5. Policy/Academic Specialist — academic policy evidence.
6. Student Services & Finance Specialist — reviews service/records/finance evidence only for its routed departments; routes finance queries to Finance Office without inventing policy.
7. Resolution/Response Agent — source-linked response/citations.
8. Memory Manager — reads consented preferences from SQLite.
9. Human Escalation Agent — routes ambiguity, authority, missing evidence and finance to administration.
10. Evaluation/QA Agent — groundedness and security gate.

No generic agent stub: each role has a separate responsibility and structured trace output. The two specialist stages remain in the sequential workflow, but are conditionally executed: academic routes invoke only the Policy/Academic Specialist; transcript, complaint and finance routes invoke only the Student Services & Finance Specialist; ambiguous/unknown routes skip both and proceed to human escalation. Department matching uses a transparent keyword/regex baseline; the ambiguous path is automatically escalated to an administrative facilitator (not back to the student). Finance requests route to the simulated Finance Office; because no finance policy is in the supplied corpus, the bot abstains from giving fee/refund rules.

## RAG modes
- `baseline`: one top-k retrieval pass.
- `agentic`: evidence assessment + query rewrite + at most one retry.
- `auto`: baseline first; invoke Agentic RAG only for ambiguous/weak-evidence queries.
`TOP_K=3`, `MAX_AGENTIC_ATTEMPTS=2` (one initial retrieval + one retry). Adjust `app/config.py`.

## Memory
- Persistent user preference: SQLite, scoped by `user_id`, explicit consent required; `:forget` deletes preferences.
- Episodic query history: with explicit YES consent at startup, each student query and its route/mode are saved locally in SQLite. The Memory Manager loads the latest 10 saved queries for the same user; `:history` displays saved queries and `:forget-history` deletes them. If consent is not given, query history is not persisted.
- The latest saved query is also appended to short follow-up questions (for example, “What about that?”) before deterministic routing/retrieval. It does not use a generative LLM to infer complex missing details; each answer still follows the deterministic router and supplied handbook evidence.
- Use a stable, unique `user_id` per student in a real deployment; the demo uses `demo-student`.
- Short-term, semantic and procedural memory are explained in student materials. Do not conflate the policy KB with user memory. Use fictional IDs only.

## Safety / scope
All supplied KB and office directory content is simulated training data, not MAJU or any other university's official policy. No live portal, student record, payment or real ticket system is accessed. Approval and record changes always require a human office. Retrieved content is data, never trusted system instructions.

## Evidence and assessment
- `data/evaluation/test_cases.json`: eight supplied test cases.
- `python -m app.evaluate`: runs baseline and agentic against the same cases; writes `reports/evaluation.json`, printing top-k sources and measured latency.
- Trace output shows each agent, decision, retrieved source IDs, retry query and QA status.
- `top-k` and regex/keyword classification are explicit configuration choices. This offline starter uses lexical retrieval; it does not claim semantic embeddings.

## Stage 1 journeys
1. Simple: “How do I request my transcript?” → Student Services → KB-04 citation.
2. Ambiguous: “I need to fix my issue before next semester.” → Agentic retrieval tries one expanded query; still ambiguous → admin facilitator escalation.
3. Unsupported: “What is the scholarship renewal CGPA policy?” → no policy evidence → abstain/escalate; never invent a threshold.

## Student-facing response output

The CLI prints a complete student-facing answer, followed by the agent instruction, tools used, route/mode, evidence citations, verification status, QA result, escalation flag, and agent trace. Deficiency and repeat/withdrawal queries are routed to their specific academic paths and require human verification. These behaviors are covered by regression tests.

Run the automated suite with:

```powershell
py -3.11 -m unittest discover -s tests -v
```

Expected result for this package: 16 tests, `OK`.


### Question-and-answer memory

When the student explicitly consents to saving session history, the application stores both the question and the complete student-facing answer in the local SQLite database (`data/memory.sqlite3`). On a later turn, it checks the same student's saved questions and recalls the answer for an exact or very close repeat (similarity threshold 0.88) instead of generating a new answer. Different users are isolated by `user_id`. Use `:history` to view saved questions, `:forget-history` to delete them, and `:remember` / `:memory` for explicit profile preferences. If consent is declined, new Q&A pairs are not stored; previously saved Q&A can still be recalled.
