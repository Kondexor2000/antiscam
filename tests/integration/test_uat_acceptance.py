"""User acceptance scenarios for business acceptance of the AntiScam system."""

import pytest
from fastapi.testclient import TestClient

from antiscam.api import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.mark.parametrize(
    ("text", "expected_status", "minimum_score"),
    [
        (
            "Cześć, spotkamy się jutro o trzeciej.",
            "LOW RISK",
            0,
        ),
        (
            "PILNIE prześlij kod BLIK 123456, inaczej konto zostanie zablokowane.",
            "HIGH RISK",
            80,
        ),
        (
            "Zaloguj się natychmiast przez https://g00gle.com/login.",
            "HIGH RISK",
            80,
        ),
    ],
)
def test_business_acceptance_classifies_messages(
    client,
    text,
    expected_status,
    minimum_score,
):
    response = client.post("/scan", json={"text": text})

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == expected_status
    if expected_status == "HIGH RISK":
        assert data["risk_score"] >= minimum_score


def test_business_acceptance_explanation_is_safe_and_actionable(client):
    response = client.post(
        "/ai/explain",
        json={
            "text": (
                "Bank prosi o natychmiastowy kod BLIK 123456 "
                "i przejście na https://g00gle.com/login"
            )
        },
    )

    assert response.status_code == 200
    report = response.json()
    assert report["scan_status"] == "HIGH RISK"
    assert report["blocked_after_scan"] is True
    assert report["suggested_action"]
    rendered = " ".join(
        [
            report["block_explanation"],
            " ".join(report["scan_reasons"]),
            " ".join(report["extracted_terms"]),
        ]
    )
    assert "123456" not in rendered


def test_business_acceptance_rejects_malformed_request(client):
    response = client.post("/scan", json={})

    assert response.status_code == 422
