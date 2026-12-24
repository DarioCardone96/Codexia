"""Endpoints for teachers and developers: how content was produced and how the system is behaving."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.agents.llm import LlmProvider
from app.api.dependencies import get_audit_reader, get_llm_provider, get_metrics, get_text_llm_provider
from app.integrations.persistence.audit import AuditReader
from app.observability.events import MetricsObserver

router = APIRouter(tags=["audit"])


@router.get("/sessions/{session_id}/audit")
def session_audit(session_id: str, reader: Annotated[AuditReader, Depends(get_audit_reader)]) -> dict:
    """Everything that happened in a session: game events and every exchange with the agents,
    including which guardrail rejected an output and when the fallback was used."""
    return reader.session_trail(session_id)


@router.get("/metrics")
def metrics(
    counters: Annotated[MetricsObserver, Depends(get_metrics)],
    reader: Annotated[AuditReader, Depends(get_audit_reader)],
    llm: Annotated[LlmProvider, Depends(get_llm_provider)],
    text_llm: Annotated[LlmProvider, Depends(get_text_llm_provider)],
) -> dict:
    return {
        "llm": {"provider": llm.name, "model": llm.model, "circuit": getattr(llm, "circuit_state", "not-applicable")},
        "text_llm": {"provider": text_llm.name, "model": text_llm.model, "circuit": getattr(text_llm, "circuit_state", "not-applicable")},
        "counters_since_start": counters.snapshot(),
        "agents": reader.agent_statistics(),
    }
