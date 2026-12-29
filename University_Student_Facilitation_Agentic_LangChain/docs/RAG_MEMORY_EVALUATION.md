# RAG, Agentic RAG, memory and evaluation notes

## Baseline vs Agentic RAG
Baseline: query → lexical retrieval top-k=3 → evidence/citation. Agentic: same initial retrieval → evidence decision → one rewrite/decomposition retrieval if needed → merge/rerank → answer or admin escalation. The controller is bounded to two attempts total. The baseline is deliberately lexical; no embeddings are claimed.

## Memory design
- Short-term: recent turns available in the active conversation; demo state only.
- Working: temporary query, intent, hits, attempts, citations and QA status; request-local.
- Episodic: previous interaction/ticket event; described but not persisted in this implementation.
- Semantic: stable facts; only consented preferences are persisted as user facts in this starter.
- Procedural: reusable workflow instructions, represented by code/policies.
- User: student-specific preferences in SQLite, partitioned by `user_id`, explicit consent and forget operation.
The knowledge base is institution policy content and must never be treated as user memory.

## Evaluation
Run `python -m app.evaluate`. It compares the same eight package-provided cases in baseline and agentic modes, records top-k source IDs, recall@3 proxy, escalation and measured latency in `reports/evaluation.json`. The supplied rubric requires at least five identical questions for the RAG comparison and an eight-case security/evaluation set; this package runs all eight in both modes. Latencies are local single-run observations, not statistically robust benchmarks. Citation correctness and groundedness require manual claim-to-source inspection.

## Important limitation
The supplied synthetic corpus has six documents and no finance policy. It also has no real deadline, fee, CGPA, repeat limit or approval rules. Do not represent it as official MAJU policy.
