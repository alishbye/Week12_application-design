# Architecture & workflow design

```mermaid
flowchart TD
 U[Student query] --> CM[1 Conversation Manager]
 CM --> IR[2 Intent & Risk Router]
 IR --> KR[3 Knowledge Retrieval Agent]
 KR --> DEC{Evidence sufficient?}
 DEC -- yes --> PS[5 Policy/Academic Specialist]
 DEC -- no / ambiguous --> ARC[4 Agentic Retrieval Controller]
 ARC --> KR2[One bounded rewritten retrieval]
 KR2 --> H[9 Human Escalation Agent]
 PS --> SS[6 Student Services & Finance Specialist]
 SS --> RR[7 Resolution/Response Agent]
 RR --> MM[8 Memory Manager]
 MM --> QA[10 Evaluation/QA Agent]
 QA --> OUT[Cited answer / admin handoff]
```

The numbered list is the ten-agent implementation. The workflow controller is conditional; it runs automatically for ambiguous/weak evidence in `auto` mode. Explicit `baseline` skips it; explicit `agentic` invokes it. `top_k=3`; max retrieval attempts=2 (initial + one retry). No open-ended loop.

## Why separate agents?
Each agent has a separate class, input state contract, output status and trace event. The router is deterministic keyword/regex classification, not an LLM. Retrieval and QA are deterministic. The specialists are domain-bounded. The resolution agent only formats retrieved content. The escalation agent has no authority to approve a student request.

## Ambiguity rule
The user is not asked to pick a department. The router labels the query ambiguous; Agentic Retrieval may do one broad decomposition/retry; evidence is not treated as sufficient; the Human Escalation Agent sends it to the administrative facilitator for clarification. This simulates an internal admin handoff; no real admin is contacted by this offline project.

## Department routing
Finance keywords (fee, payment, refund, tuition, scholarship) route to Finance. The corpus contains no finance policy, so Finance specialist returns `NO_POLICY_EVIDENCE`; response directs the student to the simulated Finance Office and invents no fee, refund or scholarship rule.

## Memory boundaries
One shared SQLite database is used, but every user-memory row is scoped by `user_id`; this is safer and simpler than one database per agent. Agents do not own independent copies of the same preference. The Memory Manager is the sole read/write boundary. Working/session state is in the request state and is not persisted. Persistent user preferences require explicit consent and can be forgotten. Episodic memory is not retained in this implementation. This avoids unnecessary duplication and cross-agent inconsistency.
