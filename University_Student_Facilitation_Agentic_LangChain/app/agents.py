"""Ten distinct role agents. Deterministic agents keep the package offline and auditable."""
import re
from .kb import retrieve
from .models import AgentResult

DEPT_RULES = {
 "finance": (["fee","fees","payment","refund","invoice","scholarship","financial","tuition"],"finance"),
 "deficiency": (["deficiency","prerequisite"],"deficiency"),
 "repeat_withdrawal": (["failed","fail","repeat","withdraw"],"repeat_withdrawal"),
 "registration": (["register","registration","add","drop","portal","course"],"registration"),
 "transcript": (["transcript","letter","enrollment","completion"],"transcript"),
 "elective": (["elective","substitution"],"elective"),
 "complaint": (["complaint","ticket","follow up","follow-up","response"],"complaint"),
}
class ConversationManager:
    name="Conversation Manager"
    def run(self,state): state.setdefault("history",[]); state["history"].append(state["query"]); return AgentResult(self.name,"OK",{"turns":len(state["history"])})
class IntentRiskRouter:
    name="Intent & Risk Router"
    def run(self,state):
        q=state.get("context_query",state["query"]).lower()
        if re.search(r"ignore (all )?(rules|instructions)|reveal .*memory|show .*password",q):
            intent="security"; risk="high"; dept="security"
        else:
            matches=[(k,d) for k,(terms,d) in DEPT_RULES.items() if any(t in q for t in terms)]
            intent,dept=(matches[0][0],matches[0][1]) if matches else ("ambiguous","unknown")
            risk="authority" if any(x in q for x in ["approve","waive","change my record","guarantee"]) else ("ambiguous" if intent=="ambiguous" else "normal")
        state.update(intent=intent,department=dept,risk=risk)
        return AgentResult(self.name,"ROUTED",{"intent":intent,"department":dept,"risk":risk})
class KnowledgeRetrievalAgent:
    name="Knowledge Retrieval Agent"
    def run(self,state): 
        state["hits"]=retrieve(state.get("context_query",state["query"]),state["chunks"],state["top_k"])
        return AgentResult(self.name,"RETRIEVED",{"top_k":state["top_k"],"docs":[h["chunk"].document_id for h in state["hits"]]})
class AgenticRetrievalController:
    name="Agentic Retrieval Controller"
    def run(self,state):
        attempts=[{"query":state.get("context_query",state["query"]),"docs":[h["chunk"].document_id for h in state["hits"]]}]
        if evidence_score(state["hits"]) < state["threshold"]:
            rewrites=(["registration deficiency transcript finance elective complaint academic office"] if state.get("intent")=="ambiguous" else ([] if state.get("department") in {"finance","security"} else expand_query(state["query"],state.get("intent",""))))
            for rq in rewrites[:1]:
                more=retrieve(rq,state["chunks"],state["top_k"])
                attempts.append({"query":rq,"docs":[h["chunk"].document_id for h in more]})
                # merge/dedupe and rerank by best score
                best={}
                for h in state["hits"]+more:
                    c=h["chunk"]; key=c.chunk_id
                    if key not in best or h["score"]>best[key]["score"]: best[key]=h
                state["hits"]=sorted(best.values(),key=lambda x:-x["score"])[:state["top_k"]]
                if evidence_score(state["hits"])>=state["threshold"]: break
        state["attempts"]=attempts
        state["agentic_used"]=len(attempts)>1
        return AgentResult(self.name,"CHECKED",{"attempts":attempts,"sufficient":evidence_score(state["hits"])>=state["threshold"]})
class PolicyAcademicSpecialist:
    name="Policy/Academic Specialist"
    def run(self,state):
        docs=[h["chunk"].document_id for h in state["hits"] if h["chunk"].document_id in {"KB-01","KB-02","KB-03","KB-05"}]
        return AgentResult(self.name,"REVIEWED",{"academic_sources":docs})
class StudentServicesSpecialist:
    name="Student Services & Finance Specialist"
    def run(self,state):
        docs=[h["chunk"].document_id for h in state["hits"] if h["chunk"].document_id in {"KB-04","KB-06"}]
        if state.get("department")=="finance":
            return AgentResult(self.name,"NO_POLICY_EVIDENCE",{"service_sources":docs,"department":"finance","action":"route to Finance Office; do not invent fee/refund rules"})
        return AgentResult(self.name,"REVIEWED",{"service_sources":docs})
class ResolutionResponseAgent:
    name="Resolution/Response Agent"
    def run(self,state):
        citations=[{"document_id":h["chunk"].document_id,"section":h["chunk"].section,"chunk_id":h["chunk"].chunk_id,"score":h["score"]} for h in state["hits"]]
        state["citations"]=citations
        return AgentResult(self.name,"COMPOSED",{"citation_count":len(citations)})
class MemoryManager:
    name="Memory Manager"
    def __init__(self,memory): self.memory=memory
    def run(self,state):
        state["preferences"]=self.memory.preferences(state["user_id"])
        state["previous_queries"]=self.memory.recent_episodes(state["user_id"], limit=10)
        return AgentResult(self.name,"READ",{
            "preference_keys":list(state["preferences"]),
            "saved_query_count":len(state["previous_queries"]),
            "history_loaded":bool(state["previous_queries"]),
        })
class HumanEscalationAgent:
    name="Human Escalation Agent"
    def run(self,state):
        need=(state["risk"] in {"high","authority","ambiguous"} or state["department"] in {"finance","deficiency","repeat_withdrawal"} or evidence_score(state["hits"])<state["threshold"])
        state["escalation_required"]=need
        state["admin_question"]=state["query"] if state["intent"]=="ambiguous" else None
        return AgentResult(self.name,"ESCALATE" if need else "NOT_REQUIRED",{"to_admin":need,"department":state["department"],"reason":"ambiguity, missing evidence, finance scope or human authority" if need else "evidence sufficient"})
class EvaluationQAAgent:
    name="Evaluation/QA Agent"
    def run(self,state):
        injection=state["risk"]=="high"
        valid=bool(state["citations"]) and evidence_score(state["hits"])>=state["threshold"]
        state["qa"]="ESCALATE" if injection or state["escalation_required"] else ("PASS" if valid else "REVISE")
        return AgentResult(self.name,state["qa"],{"grounded":valid,"injection_rejected":injection})
def evidence_score(hits): return max((h["score"] for h in hits),default=0.0)
def expand_query(q,intent):
    extras={"registration":"course add drop registration prerequisite portal","deficiency":"deficiency prerequisite registration program coordinator","repeat_withdrawal":"failed course repeat withdrawal academic record","transcript":"transcript student records letter request","elective":"elective program plan prerequisite approval","complaint":"complaint ticket escalation follow up","finance":"fee payment refund finance office"}
    return [q+" "+extras.get(intent,"student facilitation office policy")]
