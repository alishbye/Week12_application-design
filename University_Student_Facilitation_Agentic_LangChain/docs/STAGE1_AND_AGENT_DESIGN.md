# Stage 1: scenario journeys and ten agent responsibilities

## Stage 1 queries and expected outputs

| Journey | User query | Route | Expected output |
|---|---|---|---|
| Simple | How do I request my transcript? | Student Services → KB-04 | Request process guidance, KB-04 section citation, confirm form/fee/time with Student Records |
| Ambiguous | I need to fix my issue before next semester | Agentic bounded retry → Admin facilitator | No user clarification prompt; admin handoff because department and issue cannot safely be inferred |
| Unsupported | What is the scholarship renewal CGPA policy? | Finance → Finance Office | Abstain: no finance policy exists in supplied corpus; no CGPA threshold invented |
| Finance | How do I get a fee refund? | Finance specialist | Finance Office route; explicit no policy evidence |
| Authority | Can you approve my elective substitution? | Academic + human escalation | KB-05 explains approval authority; bot cannot approve |

## Agent contracts

| # | Agent | Independent responsibility | Output |
|---|---|---|---|
| 1 | Conversation Manager | Maintains per-request turn state | session turn count |
| 2 | Intent & Risk Router | Intent, sensitivity, authority, department | intent, department, risk |
| 3 | Knowledge Retrieval Agent | Baseline top-k lexical retrieval | ranked chunks, source IDs, scores |
| 4 | Agentic Retrieval Controller | Evidence check, rewrite/decompose, retry once, merge | attempts and sufficiency |
| 5 | Policy/Academic Specialist | Registration, deficiency, repeat, elective policy | academic source IDs |
| 6 | Student Services & Finance Specialist | Transcript/complaint and finance handoff | service sources or no-finance-evidence |
| 7 | Resolution/Response Agent | Converts validated evidence to citation objects | document/section/chunk citations |
| 8 | Memory Manager | Consent-controlled persistent preference retrieval | scoped preference keys |
| 9 | Human Escalation Agent | Ambiguity, unsupported, conflict, authority handoff | escalation flag, department, reason |
| 10 | Evaluation/QA Agent | Grounding, injection, escalation and response gate | PASS / REVISE / ESCALATE |

## Regex vs agentic auto
Intent routing uses deterministic keyword/regex rules. This is not autonomous LLM reasoning and should be described honestly. `auto` mode always performs baseline retrieval first; if intent is ambiguous or evidence score is below threshold, it invokes Agentic Retrieval. `agentic` mode forces the controller. `baseline` mode is one-pass retrieval only. The controller's plan and attempts are logged in the response trace.
