import pytest
from pydantic import ValidationError

from guardrails.input_guardrails import validate_lead_request
from schemas import LeadRequest


def test_validate_lead_request_accepts_validated_request() -> None:
    request = LeadRequest(
        company_url="https://example.com",
        service_offering="Inventory analytics for growing retailers",
        max_searches=2,
    )

    validated = validate_lead_request(request)

    assert validated == request


def test_validate_lead_request_rejects_invalid_data() -> None:
    with pytest.raises(ValidationError):
        validate_lead_request(
            {
                "company_url": "ftp://example.com",
                "service_offering": "short",
                "max_searches": 0,
            }
        )


def test_validate_lead_request_revalidates_model_instances() -> None:
    invalid_request = LeadRequest.model_construct(
        company_url="ftp://example.com",
        service_offering="short",
        language="French",
        max_searches=0,
    )

    with pytest.raises(ValidationError):
        validate_lead_request(invalid_request)
