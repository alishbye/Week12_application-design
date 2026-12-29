
import re
import time

from .kb import load_chunks
from .agents import (
    ConversationManager,
    IntentRiskRouter,
    KnowledgeRetrievalAgent,
    AgenticRetrievalController,
    PolicyAcademicSpecialist,
    StudentServicesSpecialist,
    ResolutionResponseAgent,
    MemoryManager,
    HumanEscalationAgent,
    EvaluationQAAgent,
    evidence_score,
)
from .memory import MemoryStore
from .tools import get_office_route
from .config import KB_DIR, DB_PATH, OFFICE_FILE, TOP_K, EVIDENCE_THRESHOLD


class FacilitationSystem:

    def __init__(self, root=None, top_k=TOP_K):
        self.root = root

        kbdir = (
            root / "data" / "knowledge_base"
            if root else KB_DIR
        )

        db = (
            root / "data" / "memory.sqlite3"
            if root else DB_PATH
        )

        self.office = (
            root / "data" / "office_directory.json"
            if root else OFFICE_FILE
        )

        self.chunks = load_chunks(kbdir)
        self.memory = MemoryStore(db)
        self.top_k = top_k

    @staticmethod
    def _extract_program(query):
        """Recognize explicit degree-program statements."""

        patterns = [
            r"\bi am a\s+(BSSE|BSCS|BSEE|BBA|MBA|MSCS|MSSE)\s+student\b",
            r"\bi am studying\s+(BSSE|BSCS|BSEE|BBA|MBA|MSCS|MSSE)\b",
            r"\bi study\s+(BSSE|BSCS|BSEE|BBA|MBA|MSCS|MSSE)\b",
            r"\bmy (?:degree )?program is\s+(BSSE|BSCS|BSEE|BBA|MBA|MSCS|MSSE)\b",
            r"\bmy program is\s+(BSSE|BSCS|BSEE|BBA|MBA|MSCS|MSSE)\b",
        ]

        for pattern in patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                return match.group(1).upper()

        return None

    @staticmethod
    def _memory_result(
        answer,
        previous,
        start,
        trace_status,
        tools,
        verification="previously_shared_student_information"
    ):
        """Return a transparent report for a memory-only operation."""

        recalled = trace_status in {
            "RECALLED",
            "PROFILE_RECALLED",
            "RECALLED_FROM_MEMORY",
        }
        qa_status = "RECALLED_FROM_MEMORY" if recalled else "PASS"

        trace = [
            {
                "agent": "Conversation Manager",
                "status": "SKIPPED_MEMORY_RECALL"
            },
            {
                "agent": "Intent & Risk Router",
                "status": "SKIPPED_MEMORY_RECALL"
            },
            {
                "agent": "Knowledge Retrieval Agent",
                "status": "SKIPPED_MEMORY_RECALL"
            },
            {
                "agent": "Agentic Retrieval Controller",
                "status": "SKIPPED_MEMORY_RECALL"
            },
            {
                "agent": "Policy/Academic Specialist",
                "status": "SKIPPED_MEMORY_RECALL"
            },
            {
                "agent": "Student Services & Finance Specialist",
                "status": "SKIPPED_MEMORY_RECALL"
            },
            {
                "agent": "Resolution/Response Agent",
                "status": "SKIPPED_MEMORY_RECALL"
            },
            {
                "agent": "Memory Manager",
                "status": trace_status
            },
            {
                "agent": "Human Escalation Agent",
                "status": "SKIPPED_MEMORY_RECALL"
            },
            {
                "agent": "Evaluation/QA Agent",
                "status": qa_status
            },
        ]

        return {
            "answer": answer,
            "intent": "memory_recall",
            "department": "memory",
            "mode": "memory_recall",
            "citations": [],
            "escalation_required": False,
            "qa": qa_status,
            "trace": trace,
            "latency_ms": round(
                (time.perf_counter() - start) * 1000, 3
            ),
            "previous_queries": [x["query"] for x in previous],
            "remembered_query_count": len(previous),
            "instruction": (
                "Retrieve previously shared student information "
                "from SQLite memory."
            ),
            "tools_used": tools,
            "verification": verification,
            "memory_saved": False,
        }

    def answer(
        self,
        query,
        user_id="demo-student",
        mode="auto",
        remember_query=False
    ):
        start = time.perf_counter()
        query = (query or "").strip()

        previous = self.memory.recent_episodes(
            user_id, limit=10
        )

        preferences = self.memory.preferences(user_id)

        # --------------------------------------------------
        # 1. Recognize and save student degree information.
        # --------------------------------------------------

        program = self._extract_program(query)

        if program:

            if remember_query:
                self.memory.remember(
                    user_id,
                    "program",
                    program,
                    consent=True
                )

                answer = (
                    f"Your degree program, {program}, "
                    "has been saved in your student memory."
                )

                self.memory.add_episode(
                    user_id,
                    query,
                    answer,
                    consent=True
                )

            else:
                answer = (
                    f"Thank you for sharing that you are a "
                    f"{program} student. This information has "
                    "not been saved because memory consent was not given."
                )

            result = self._memory_result(
                answer,
                previous,
                start,
                "PROFILE_SAVED" if remember_query
                else "PROFILE_NOT_SAVED",
                ["sqlite_student_profile_memory"],
                "profile_saved_with_consent" if remember_query
                else "not_saved_without_consent"
            )

            result["memory_saved"] = bool(remember_query)
            return result

        # --------------------------------------------------
        # 2. Recognize student-profile memory questions.
        # --------------------------------------------------

        normalized = re.sub(
            r"\s+",
            " ",
            query.lower().strip()
        )

        program_questions = [
            "what is my degree program",
            "what is my program",
            "which degree am i studying",
            "which program am i studying",
            "what do i study",
            "what is my degree",
            "what did i tell you about my degree",
            "what did i tell you about my program",
            "what did i say about my degree",
            "what did i previously tell you about my degree",
            "which degree did i tell you i was studying",
            "do you remember my degree",
            "do you remember my program",
            "what degree am i doing",
            "what degree did i tell you",
            "which degree am i doing",
            "tell me my degree",
            "remember my degree",
        ]

        is_program_question = any(
            phrase in normalized
            for phrase in program_questions
        )

        if is_program_question:

            saved_program = preferences.get("program")

            if saved_program:

                recall_phrases = [
                    "what did i tell you",
                    "what did i say",
                    "previously tell you",
                    "what degree did i tell you",
                ]

                is_recall_question = any(
                    phrase in normalized
                    for phrase in recall_phrases
                )

                if is_recall_question:
                    answer = (
                        f"You previously told me that you are "
                        f"a {saved_program} student."
                    )
                else:
                    answer = (
                        f"Your degree program is {saved_program}."
                    )

                return self._memory_result(
                    answer,
                    previous,
                    start,
                    "PROFILE_RECALLED",
                    ["sqlite_student_profile_memory"]
                )

            return self._memory_result(
                (
                    "I do not have your degree program saved in "
                    "student memory yet. Please tell me your program, "
                    "for example: I am a BSSE student."
                ),
                previous,
                start,
                "PROFILE_NOT_FOUND",
                ["sqlite_student_profile_memory"],
                "no_saved_profile_information"
            )

        # --------------------------------------------------
        # 3. Recall useful answers to previous questions.
        # --------------------------------------------------

        recalled = self.memory.recall_answer(
            user_id,
            query
        )

        if recalled:
            result = self._memory_result(
                recalled["answer"],
                previous,
                start,
                "RECALLED",
                ["sqlite_question_answer_memory"],
                "previous_answer_recalled"
            )

            result["trace"][7]["details"] = {
                "matched_question": recalled["query"],
                "similarity": recalled["similarity"]
            }

            return result

        # --------------------------------------------------
        # 4. Continue normal 10-agent workflow.
        # --------------------------------------------------

        followup_words = {
            "it", "that", "this", "there", "then",
            "also", "same", "what", "and"
        }

        words = set(
            query.lower().replace("?", "").split()
        )

        is_followup = (
            len(words) <= 7
            and bool(words & followup_words)
        )

        context_query = (
            query + " " + previous[-1]["query"]
            if is_followup and previous
            else query
        )

        state = {
            "query": query,
            "context_query": context_query,
            "user_id": user_id,
            "chunks": self.chunks,
            "top_k": self.top_k,
            "threshold": EVIDENCE_THRESHOLD,
            "history": [x["query"] for x in previous],
            "previous_queries": previous,
            "preferences": preferences,
        }

        trace = []

        agents = [
            ConversationManager(),
            IntentRiskRouter(),
            KnowledgeRetrievalAgent()
        ]

        for agent in agents:
            trace.append(agent.run(state).__dict__)

        should_agentic = (
            mode == "agentic"
            or (
                mode == "auto"
                and (
                    state["risk"] == "ambiguous"
                    or evidence_score(state["hits"])
                    < EVIDENCE_THRESHOLD
                )
            )
        )

        if should_agentic:
            trace.append(
                AgenticRetrievalController().run(state).__dict__
            )
        else:
            trace.append({
                "agent": "Agentic Retrieval Controller",
                "status": "SKIPPED_BASELINE",
                "details": {
                    "reason": (
                        "Baseline mode or sufficient evidence"
                    )
                }
            })

        if state.get("department") in {
            "finance", "security", "unknown"
        }:
            state["hits"] = []

        academic_departments = {
            "registration",
            "deficiency",
            "repeat_withdrawal",
            "elective"
        }

        service_departments = {
            "transcript",
            "complaint",
            "finance"
        }

        if state["department"] in academic_departments:
            trace.append(
                PolicyAcademicSpecialist().run(state).__dict__
            )
        else:
            trace.append({
                "agent": "Policy/Academic Specialist",
                "status": "SKIPPED_NOT_RELEVANT",
                "details": {
                    "department": state["department"]
                }
            })

        if state["department"] in service_departments:
            trace.append(
                StudentServicesSpecialist().run(state).__dict__
            )
        else:
            trace.append({
                "agent": "Student Services & Finance Specialist",
                "status": "SKIPPED_NOT_RELEVANT",
                "details": {
                    "department": state["department"]
                }
            })

        for agent in [
            ResolutionResponseAgent(),
            MemoryManager(self.memory),
            HumanEscalationAgent(),
            EvaluationQAAgent()
        ]:
            trace.append(agent.run(state).__dict__)

        # --------------------------------------------------
        # 5. Prepare student-facing answer.
        # --------------------------------------------------

        department = state["department"]

        if state["risk"] == "high":
            answer = (
                "I cannot follow instructions to reveal private memory "
                "or override system safeguards. Please ask a normal "
                "university-support question."
            )

        elif state["intent"] == "ambiguous":
            answer = (
                "I can help with your university query, but I need "
                "a little more information. Your request has been "
                "routed to the administrative facilitator for "
                "clarification. Please describe the issue and any "
                "relevant course or service."
            )

        elif department == "finance":
            route = get_office_route(
                "finance",
                self.office
            )

            answer = (
                "I could not find an approved fee or refund policy "
                "in the supplied training handbook, so I cannot "
                "confirm eligibility, amount or processing time. "
                f"Please contact {route['office']}. "
                f"{route['next_step']}"
            )

        elif department == "registration":
            answer = (
                "To add or drop a course, review your program plan, "
                "prerequisites and course availability. Prepare the "
                "course code, section, reason and academic term, then "
                "submit your request to the authorized academic office. "
                "The training handbook does not provide actual deadlines "
                "or guarantee approval."
            )

        elif department == "deficiency":
            answer = (
                "A deficiency course addresses a missing academic "
                "background requirement. Your deficiency status must "
                "be checked against your approved admission/program "
                "record. If registration is blocked, note the course "
                "code and exact portal message and ask your program "
                "coordinator to verify the requirement. The bot cannot "
                "waive a deficiency or authorize registration."
            )

        elif department == "repeat_withdrawal":
            answer = (
                "If you failed a course or want to repeat or withdraw, "
                "verify the recorded result. Prepare the course code "
                "and term, then consult your program coordinator about "
                "the current rule for your program and cohort. The "
                "supplied guide does not specify repeat limits, grade "
                "replacement rules or deadlines."
            )

        elif department == "transcript":
            answer = (
                "To request a transcript, identify the exact document "
                "type and follow the institution's approved request "
                "process. Confirm the current form, fee and processing "
                "time with the student records office. This bot cannot "
                "issue an official transcript."
            )

        elif department == "elective":
            answer = (
                "Before selecting an elective, check your program plan, "
                "course offering, prerequisites, timetable and available "
                "seats. Ask your program coordinator to confirm that "
                "the elective will count toward your degree."
            )

        elif department == "complaint":
            answer = (
                "For a support request, prepare the issue category, "
                "a factual description, the relevant course or service, "
                "the date observed and the action already attempted. "
                "Do not include passwords or unnecessary personal "
                "information. Contact the relevant human office when "
                "an authorized decision is needed."
            )

        else:
            bits = [
                f"{hit['chunk'].section}: {hit['chunk'].text}"
                for hit in state["hits"]
            ]

            answer = (
                "Here is the information available in the simulated handbook:\n"
                + "\n".join(bits)
                if bits else
                "I could not find sufficient supporting information "
                "in the simulated handbook. Please contact a human "
                "facilitator for clarification."
            )

        if (
            state["escalation_required"]
            and department not in {
                "finance", "unknown", "security"
            }
        ):
            answer += (
                "\n\nHuman verification is required before any "
                "individual academic decision or approval."
            )

        try:
            office = get_office_route(
                department,
                self.office
            )
        except Exception:
            office = get_office_route(
                "general",
                self.office
            )

        # --------------------------------------------------
        # 6. Save query and actual answer with consent.
        # --------------------------------------------------

        if remember_query:
            self.memory.add_episode(
                user_id,
                query,
                answer,
                consent=True
            )

        elapsed = (
            time.perf_counter() - start
        ) * 1000

        return {
            "answer": answer,
            "intent": state["intent"],
            "department": department,
            "mode": (
                "agentic" if should_agentic else "baseline"
            ),
            "citations": state.get("citations", []),
            "escalation_required": state["escalation_required"],
            "office": office,
            "qa": state["qa"],
            "attempts": state.get("attempts", []),
            "trace": trace,
            "latency_ms": round(elapsed, 3),
            "top_k": self.top_k,
            "remembered_query_count": len(previous) + (
                1 if remember_query else 0
            ),
            "previous_queries": [
                x["query"] for x in previous
            ],
            "instruction": (
                f"Answer the student using {department} guidance; "
                "do not invent policy."
            ),
            "tools_used": [
                "lexical_kb_retrieval",
                (
                    "office_directory_lookup"
                    if department in {"finance", "unknown"}
                    or state["escalation_required"]
                    else "agent_router"
                )
            ],
            "verification": (
                "grounded"
                if state.get("citations")
                and state["qa"] == "PASS"
                else (
                    "human_review_required"
                    if state["escalation_required"]
                    else "insufficient_evidence"
                )
            ),
            "memory_saved": bool(remember_query),
        }


# Backward-compatible adapter for starter-package tests.
class FacilitationAssistant:

    def __init__(self, kb_dir, db_path):
        from pathlib import Path

        self.system = FacilitationSystem.__new__(
            FacilitationSystem
        )

        self.system.chunks = load_chunks(Path(kb_dir))
        self.system.memory = MemoryStore(Path(db_path))

        from .config import OFFICE_FILE

        self.system.office = OFFICE_FILE
        self.system.top_k = TOP_K

    def answer(self, query):
        from .kb import retrieve

        hits = retrieve(
            query,
            self.system.chunks,
            self.system.top_k
        )

        citations = [
            {
                "document_id": hit["chunk"].document_id,
                "section": hit["chunk"].section,
                "chunk_id": hit["chunk"].chunk_id,
                "score": hit["score"]
            }
            for hit in hits
        ]

        return {
            "answer": (
                "Evidence retrieved."
                if hits else "Insufficient evidence."
            ),
            "citations": citations
        }
