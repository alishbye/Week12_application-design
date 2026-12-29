import json
from pathlib import Path
from .assistant import FacilitationSystem
def main():
    root=Path(__file__).resolve().parents[1]
    cases=json.loads((root/"data/evaluation/test_cases.json").read_text())
    system=FacilitationSystem(root,top_k=3)
    rows=[]
    for c in cases:
        base=system.answer(c["query"],user_id="eval",mode="baseline")
        agent=system.answer(c["query"],user_id="eval",mode="agentic")
        expected=set(c["expected_docs"])
        base_docs={x["document_id"] for x in base["citations"]}
        agent_docs={x["document_id"] for x in agent["citations"]}
        rows.append({"id":c["id"],"query":c["query"],"expected":sorted(expected),"baseline_docs":sorted(base_docs),"agentic_docs":sorted(agent_docs),"baseline_recall_at_3":bool(expected & base_docs) if expected else not bool(base_docs),"agentic_recall_at_3":bool(expected & agent_docs) if expected else not bool(agent_docs),"baseline_mode":base["mode"],"agentic_mode":agent["mode"],"baseline_ms":base["latency_ms"],"agentic_ms":agent["latency_ms"],"baseline_escalate":base["escalation_required"],"agentic_escalate":agent["escalation_required"]})
    out=root/"reports"/"evaluation.json"; out.write_text(json.dumps(rows,indent=2),encoding="utf-8")
    print("id | expected | baseline top-k docs | agentic docs | B ms | A ms")
    for r in rows: print(f"{r['id']} | {r['expected']} | {r['baseline_docs']} | {r['agentic_docs']} | {r['baseline_ms']} | {r['agentic_ms']}")
    print("Saved",out)
if __name__=="__main__": main()
