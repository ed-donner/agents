"""Deterministic validation for pipeline input."""

from schemas import LeadRequest


def validate_lead_request(request: object) -> LeadRequest:
    """Revalidate a request before any pipeline stage performs API work."""
    data = (
        request.model_dump(mode="python", warnings=False)
        if isinstance(request, LeadRequest)
        else request
    )
    return LeadRequest.model_validate(data)
