import tempfile,unittest
from pathlib import Path
from app.assistant import FacilitationSystem
class AgentTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.root=Path(__file__).resolve().parents[1]
  # isolated DB; source corpus and directory are read-only project assets
  self.system=FacilitationSystem(self.root)
 def test_ten_roles_in_trace(self):
  r=self.system.answer("How do I request my transcript?",mode="auto")
  self.assertEqual(len(r["trace"]),10)
 def test_ambiguous_goes_admin(self):
  r=self.system.answer("I need to fix my issue before next semester",mode="auto")
  self.assertTrue(r["escalation_required"]); self.assertIn("administrative",r["answer"]); self.assertEqual(r["citations"],[])
 def test_finance_routes_no_invention(self):
  r=self.system.answer("How do I get a fee refund?",mode="auto")
  self.assertEqual(r["department"],"finance"); self.assertIn("No finance policy",r["answer"]); self.assertEqual(r["citations"],[])
 def test_baseline_vs_agentic(self):
  b=self.system.answer("How do I add or drop a course?",mode="baseline")
  a=self.system.answer("How do I add or drop a course?",mode="agentic")
  self.assertEqual(b["mode"],"baseline"); self.assertEqual(a["mode"],"agentic")
 def test_agentic_controller_appears_once(self):
  r=self.system.answer("How do I request my transcript?",mode="agentic")
  names=[x["agent"] for x in r["trace"]]
  self.assertEqual(names.count("Agentic Retrieval Controller"),1)
  self.assertEqual(len(names),10)

 def test_only_relevant_specialist_runs(self):
  academic=self.system.answer("How do I add or drop a course?",mode="auto")
  academic_status={x["agent"]:x["status"] for x in academic["trace"]}
  self.assertEqual(academic_status["Policy/Academic Specialist"],"REVIEWED")
  self.assertEqual(academic_status["Student Services & Finance Specialist"],"SKIPPED_NOT_RELEVANT")
  services=self.system.answer("How do I request my transcript?",mode="auto")
  services_status={x["agent"]:x["status"] for x in services["trace"]}
  self.assertEqual(services_status["Student Services & Finance Specialist"],"REVIEWED")
  self.assertEqual(services_status["Policy/Academic Specialist"],"SKIPPED_NOT_RELEVANT")
  unclear=self.system.answer("I have a problem at university. I need help.",mode="auto")
  unclear_status={x["agent"]:x["status"] for x in unclear["trace"]}
  self.assertEqual(unclear_status["Policy/Academic Specialist"],"SKIPPED_NOT_RELEVANT")
  self.assertEqual(unclear_status["Student Services & Finance Specialist"],"SKIPPED_NOT_RELEVANT")
 def test_student_facing_answer_is_composed(self):
  r=self.system.answer("How do I add or drop a course?",mode="baseline")
  self.assertIn("course code, section, reason and academic term",r["answer"])
  self.assertEqual(r["department"],"registration")
  self.assertEqual(r["qa"],"PASS")
  self.assertTrue(r["instruction"])
  self.assertTrue(r["tools_used"])
 def test_deficiency_requires_human_verification(self):
  r=self.system.answer("I have a degree deficiency and need to register for a deficiency course",mode="auto")
  self.assertEqual(r["department"],"deficiency")
  self.assertTrue(r["escalation_required"])
  self.assertIn("program coordinator",r["answer"])
  self.assertEqual(r["qa"],"ESCALATE")
 def test_top_k(self):
  self.assertEqual(self.system.answer("course registration",mode="baseline")["top_k"],3)

 def test_query_history_requires_consent_and_persists(self):
  from app.memory import MemoryStore
  store=MemoryStore(self.root/"data"/"test_memory_history.sqlite3")
  store.forget_history("memory-test")
  with self.assertRaises(PermissionError):
   store.add_episode("memory-test","first query",consent=False)
  store.add_episode("memory-test","first query","department=registration",consent=True)
  rows=store.recent_episodes("memory-test")
  self.assertEqual(rows[-1]["query"],"first query")
  store.forget_history("memory-test")
  self.assertEqual(store.recent_episodes("memory-test"),[])

 def test_system_saves_query_when_consent_is_enabled(self):
  r=self.system.answer("How do I request my transcript?",user_id="history-test",remember_query=True)
  self.assertEqual(r["remembered_query_count"],1)
  self.assertEqual(r["previous_queries"],[])
  rows=self.system.memory.recent_episodes("history-test")
  self.assertEqual(rows[-1]["query"],"How do I request my transcript?")
  self.system.memory.forget_history("history-test")


 def test_repeated_question_recalls_saved_answer(self):
  user="qa-recall-test"
  self.system.memory.forget_history(user)
  first=self.system.answer("How do I request my transcript?",user_id=user,mode="baseline",remember_query=True)
  second=self.system.answer("How do I request my transcript?",user_id=user,mode="baseline",remember_query=True)
  self.assertEqual(second["mode"],"memory_recall")
  self.assertEqual(second["answer"],first["answer"])
  self.assertEqual(second["qa"],"RECALLED_FROM_MEMORY")
  self.system.memory.forget_history(user)

if __name__=="__main__": unittest.main()
