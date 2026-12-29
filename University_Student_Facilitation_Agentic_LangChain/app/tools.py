import json, uuid
ALLOWED={"registration","deficiency","repeat_withdrawal","transcript","elective","complaint","finance","general"}
def get_office_route(issue_type,path):
    if issue_type not in ALLOWED: raise ValueError("Unknown issue category")
    data=json.loads(path.read_text(encoding="utf-8"))
    return data.get(issue_type,data["general"])
def create_escalation_ticket(summary,category):
    if category not in ALLOWED: raise ValueError("Unknown category")
    safe=" ".join(summary.split())[:240]
    return {"ticket_id":"SIM-"+uuid.uuid4().hex[:8].upper(),"status":"SIMULATED_NOT_SUBMITTED","category":category,"summary":safe}
