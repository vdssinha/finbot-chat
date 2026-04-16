from collections import defaultdict

SESSION_LIMIT = 20

_counts: dict[str, int] = defaultdict(int)


def increment(session_id: str) -> None:
    _counts[session_id] += 1


def is_over_limit(session_id: str) -> bool:
    return _counts[session_id] >= SESSION_LIMIT


def reset(session_id: str) -> None:
    _counts[session_id] = 0


def count(session_id: str) -> int:
    return _counts[session_id]
