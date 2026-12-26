"""Minimal operational checks. Never return connection strings or exception details."""
from fastapi import HTTPException

def readiness(session_factory, statement):
    try:
        with session_factory() as session:
            session.execute(statement)
    except Exception:
        raise HTTPException(503,"Database unavailable") from None
    return {"status":"ok"}

def liveness():
    return {"status":"ok"}
