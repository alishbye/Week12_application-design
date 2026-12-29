from dataclasses import dataclass, field
from typing import Any
@dataclass
class Chunk:
    document_id: str
    title: str
    version: str
    effective_date: str
    section: str
    chunk_id: str
    text: str
@dataclass
class AgentResult:
    agent: str
    status: str
    details: dict[str, Any] = field(default_factory=dict)
