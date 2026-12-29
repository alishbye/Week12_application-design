
import re
import sqlite3
from contextlib import contextmanager
from difflib import SequenceMatcher
from pathlib import Path


def normalize_question(value: str) -> str:
    value = (value or "").lower().strip()
    value = re.sub(r"[^a-z0-9\s]", " ", value)
    return re.sub(r"\s+", " ", value)


class MemoryStore:
    """SQLite memory for student preferences and consented Q&A history."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

        # Every connection is explicitly closed by _connection().
        with self._connection() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS preferences (
                    user_id TEXT,
                    key TEXT,
                    value TEXT,
                    PRIMARY KEY(user_id, key)
                )
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS episodes (
                    user_id TEXT,
                    query TEXT,
                    outcome TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)

    @contextmanager
    def _connection(self):
        """Open, commit/rollback, and always close a SQLite connection."""
        db = sqlite3.connect(self.path)
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def remember(self, user_id, key, value, consent):
        if not consent:
            raise PermissionError("Explicit consent required.")

        key = str(key).strip().lower()
        value = str(value).strip()

        if not key or not value:
            raise ValueError("Preference key and value cannot be empty.")

        with self._connection() as db:
            db.execute(
                "INSERT OR REPLACE INTO preferences VALUES (?, ?, ?)",
                (user_id, key, value)
            )

    def preferences(self, user_id):
        with self._connection() as db:
            rows = db.execute(
                "SELECT key, value FROM preferences WHERE user_id=?",
                (user_id,)
            ).fetchall()

        return dict(rows)

    def add_episode(self, user_id, query, outcome="", consent=False):
        if not consent:
            raise PermissionError("Explicit consent required.")

        with self._connection() as db:
            db.execute(
                "INSERT INTO episodes(user_id, query, outcome) VALUES (?, ?, ?)",
                (user_id, query, outcome)
            )

    def recent_episodes(self, user_id, limit=10):
        with self._connection() as db:
            rows = db.execute("""
                SELECT query, outcome, created_at
                FROM episodes
                WHERE user_id=?
                ORDER BY rowid DESC
                LIMIT ?
            """, (user_id, limit)).fetchall()

        return [
            {
                "query": q,
                "outcome": outcome or "",
                "created_at": created or ""
            }
            for q, outcome, created in reversed(rows)
        ]

    def recall_answer(self, user_id, query, threshold=0.92):
        """Recall only useful answers to very similar previous questions."""

        target = normalize_question(query)

        if not target:
            return None

        with self._connection() as db:
            rows = db.execute("""
                SELECT query, outcome
                FROM episodes
                WHERE user_id=?
                ORDER BY rowid DESC
                LIMIT 100
            """, (user_id,)).fetchall()

        best = None
        best_score = 0.0

        for old_query, outcome in rows:
            answer = (outcome or "").strip()

            if not answer:
                continue

            # Do not recall generic clarification or escalation responses.
            low_value_phrases = [
                "i can help with your university query",
                "need a little more information",
                "routed to the administrative facilitator",
                "could not find sufficient supporting information",
                "human verification is required"
            ]

            if any(
                phrase in answer.lower()
                for phrase in low_value_phrases
            ):
                continue

            old_normalized = normalize_question(old_query)
            score = SequenceMatcher(
                None, target, old_normalized
            ).ratio()

            if score > best_score:
                best = (old_query, answer)
                best_score = score

        if best and best_score >= threshold:
            return {
                "query": best[0],
                "answer": best[1],
                "similarity": round(best_score, 3)
            }

        return None

    def forget(self, user_id, key=None):
        with self._connection() as db:
            if key:
                db.execute(
                    "DELETE FROM preferences WHERE user_id=? AND key=?",
                    (user_id, key)
                )
            else:
                db.execute(
                    "DELETE FROM preferences WHERE user_id=?",
                    (user_id,)
                )

    def forget_history(self, user_id):
        with self._connection() as db:
            db.execute(
                "DELETE FROM episodes WHERE user_id=?",
                (user_id,)
            )
