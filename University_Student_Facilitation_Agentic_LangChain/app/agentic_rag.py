from .kb import retrieve
from .agents import expand_query, evidence_score
def agentic_retrieve(query,chunks,top_k=3,max_attempts=2,threshold=1.0):
    hits=retrieve(query,chunks,top_k); attempts=[{"query":query,"docs":[h["chunk"].document_id for h in hits]}]
    if evidence_score(hits)<threshold and max_attempts>1:
        rewritten=expand_query(query,"")[0]; retry=retrieve(rewritten,chunks,top_k)
        attempts.append({"query":rewritten,"docs":[h["chunk"].document_id for h in retry]})
        best={h["chunk"].chunk_id:h for h in hits+retry}; hits=sorted(best.values(),key=lambda x:-x["score"])[:top_k]
    return {"hits":hits,"attempts":attempts,"sufficient":evidence_score(hits)>=threshold}
