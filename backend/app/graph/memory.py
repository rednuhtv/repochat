from collections import defaultdict, deque
from dataclasses import dataclass
from functools import lru_cache

_MAX_TURNS_PER_SESSION = 10


@dataclass(frozen=True)
class Turn:
    question: str
    answer: str


class SessionMemory:
    """In-process, per-session conversation history.

    Scoped to a single backend instance — fine for this project's scope, but
    called out in the README as a place a real deployment would swap in
    Redis so memory survives restarts and works across multiple instances.
    """

    def __init__(self, max_turns: int = _MAX_TURNS_PER_SESSION):
        self._sessions: dict[str, deque[Turn]] = defaultdict(lambda: deque(maxlen=max_turns))

    def get_history(self, session_id: str | None) -> list[Turn]:
        if not session_id:
            return []
        return list(self._sessions[session_id])

    def append(self, session_id: str | None, question: str, answer: str) -> None:
        if not session_id:
            return
        self._sessions[session_id].append(Turn(question=question, answer=answer))


@lru_cache
def get_session_memory() -> SessionMemory:
    return SessionMemory()
