import hashlib
import uuid


def repo_id_for(slug: str, commit_sha: str) -> str:
    digest = hashlib.sha256(f"{slug.lower()}@{commit_sha}".encode()).hexdigest()
    return digest[:16]


def chunk_id_for(repo_id: str, file_path: str, start_line: int, end_line: int) -> str:
    # Deterministic UUID so it doubles as a valid Qdrant point ID.
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{repo_id}:{file_path}:{start_line}:{end_line}"))
