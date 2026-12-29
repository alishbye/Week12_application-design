"""LangChain LCEL adapter. Falls back to identical local pipeline if LangChain is absent."""
try:
    from langchain_core.runnables import RunnableLambda
    LANGCHAIN_AVAILABLE=True
except ImportError:
    RunnableLambda=None; LANGCHAIN_AVAILABLE=False
from .assistant import FacilitationSystem
def build_chain(system=None):
    system=system or FacilitationSystem()
    if LANGCHAIN_AVAILABLE:
        # LCEL chain makes the orchestration a runnable and keeps domain agents as auditable nodes.
        return RunnableLambda(lambda x: system.answer(x["query"],x.get("user_id","demo-student"),x.get("mode","auto")))
    return LocalRunnable(system)
class LocalRunnable:
    def __init__(self,system): self.system=system
    def invoke(self,x): return self.system.answer(x["query"],x.get("user_id","demo-student"),x.get("mode","auto"))
