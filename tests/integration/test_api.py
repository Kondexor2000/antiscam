"""Integration tests for API endpoints."""
import pytest
from fastapi.testclient import TestClient
from antiscam.api import app


@pytest.fixture
def client():
    """Create a test client for the API."""
    return TestClient(app)


class TestHomeEndpoint:
    """Test home endpoint."""

    def test_home_endpoint_returns_200(self, client):
        """Test home endpoint returns 200 status."""
        response = client.get("/")
        assert response.status_code == 200

    def test_home_endpoint_returns_message(self, client):
        """Test home endpoint returns expected message."""
        response = client.get("/")
        data = response.json()
        assert "message" in data
        assert "AntiScam API is running" in data["message"]


class TestScanEndpoint:
    """Test scan endpoint."""

    def test_scan_safe_message(self, client):
        """Test scanning a safe message."""
        response = client.post(
            "/scan",
            json={"text": "Cześć, spotkamy się normalnie o trzeciej."}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "LOW RISK"
        assert data["risk_score"] < 50

    def test_scan_high_risk_message(self, client):
        """Test scanning a high-risk message."""
        response = client.post(
            "/scan",
            json={"text": "BLIK 123456 wyślij kod natychmiast potwierdź!"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "HIGH RISK"

    def test_scan_saves_risky_message(self, client, monkeypatch):
        saved_messages = []
        monkeypatch.setattr("antiscam.database.is_message_accepted", lambda text: False)
        monkeypatch.setattr(
            "antiscam.database.save_suspicious_message",
            lambda text, status: saved_messages.append((text, status)),
        )

        response = client.post(
            "/scan",
            json={"text": "BLIK 123456 wyślij kod natychmiast potwierdź!"}
        )

        assert response.status_code == 200
        assert saved_messages == [
            ("BLIK 123456 wyślij kod natychmiast potwierdź!", "HIGH RISK")
        ]

    def test_scan_accepted_message_is_low_risk_without_changing_score(self, client, monkeypatch):
        monkeypatch.setattr(
            "antiscam.database.is_message_accepted",
            lambda text: True,
        )
        monkeypatch.setattr(
            "antiscam.database.save_suspicious_message",
            lambda text, status: pytest.fail("accepted message must not be saved"),
        )
        monkeypatch.setattr(
            "antiscam.api.calculate_risk",
            lambda text: {"status": "HIGH RISK", "risk_score": 92, "reasons": [], "safe_links": [], "risky_links": []},
        )

        response = client.post("/scan", json={"text": "approved message"})

        assert response.status_code == 200
        assert response.json()["status"] == "LOW RISK"
        assert response.json()["risk_score"] == 92
        assert response.json()["is_accepted"] is True

    def test_scan_does_not_save_low_risk_message(self, client, monkeypatch):
        saved_messages = []
        monkeypatch.setattr(
            "antiscam.database.save_suspicious_message",
            lambda text, status: saved_messages.append((text, status)),
        )

        response = client.post(
            "/scan",
            json={"text": "Cześć, spotkamy się normalnie o trzeciej."}
        )

        assert response.status_code == 200
        assert saved_messages == []

    def test_scan_deobfuscates_blik_message(self, client):
        """Test scan endpoint normalizes obfuscated BLIK wording."""
        response = client.post(
            "/scan",
            json={"text": "В L Ι К 123456 k o d natychmiast"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "HIGH RISK"

    def test_scan_response_structure(self, client):
        """Test response has required fields."""
        response = client.post(
            "/scan",
            json={"text": "Test message"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "risk_score" in data
        assert "reasons" in data
        assert "safe_links" in data
        assert "risky_links" in data

    def test_scan_empty_message(self, client):
        """Test scanning empty message."""
        response = client.post(
            "/scan",
            json={"text": ""}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["risk_score"] == 0

    def test_scan_missing_text_field(self, client):
        """Test scan endpoint returns 422 for missing text field."""
        response = client.post(
            "/scan",
            json={}
        )
        assert response.status_code == 422

    def test_scan_invalid_json(self, client):
        """Test scan endpoint with invalid JSON."""
        response = client.post(
            "/scan",
            content="invalid json"
        )
        assert response.status_code == 422

    def test_scan_with_trusted_links(self, client):
        """Test scanning message with trusted links."""
        response = client.post(
            "/scan",
            json={"text": "Sprawdź artykuł na https://google.com"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["safe_links"]) > 0

    def test_scan_with_risky_links(self, client):
        """Test scanning message with risky links."""
        response = client.post(
            "/scan",
            json={"text": "Kliknij https://malicious-phishing.com"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["risky_links"]) > 0

    def test_scan_typosquatting_link_is_high_risk(self, client):
        """Test scan endpoint flags edit-distance domain spoofing."""
        response = client.post(
            "/scan",
            json={"text": "Pilnie kliknij https://g00gle.com/login"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "HIGH RISK"
        assert any("Typosquatting links" in reason for reason in data["reasons"])

    def test_scan_with_blik_code(self, client):
        """Test scanning message with BLIK code."""
        response = client.post(
            "/scan",
            json={"text": "Kod BLIK 654321"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["risk_score"] >= 30

    def test_scan_multiple_requests(self, client):
        """Test multiple scan requests work correctly."""
        messages = [
            "Cześć",
            "BLIK 123456",
            "https://google.com",
            "Potwierdź dane szybko"
        ]
        responses = []
        for msg in messages:
            response = client.post("/scan", json={"text": msg})
            assert response.status_code == 200
            responses.append(response.json())

        # Verify responses are independent
        assert len(responses) == len(messages)
        for resp in responses:
            assert "status" in resp

    def test_scan_long_message(self, client):
        """Test scanning very long message."""
        long_text = "test " * 1000
        response = client.post(
            "/scan",
            json={"text": long_text}
        )
        assert response.status_code == 200
        data = response.json()
        assert "risk_score" in data

    def test_scan_unicode_characters(self, client):
        """Test scanning message with unicode characters."""
        response = client.post(
            "/scan",
            json={"text": "Cześć 你好 مرحبا 🎉"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "status" in data

    def test_scan_risk_score_range(self, client):
        """Test risk score is always in valid range."""
        messages = [
            "Cześć",
            "BLIK 123456 kod przelew natychmiast",
            "https://google.com https://phishing.com"
        ]
        for msg in messages:
            response = client.post("/scan", json={"text": msg})
            data = response.json()
            assert 0 <= data["risk_score"] <= 100


class TestEndpointIntegration:
    """Test integration between endpoints."""

    def test_endpoints_independent(self, client):
        """Test endpoints don't affect each other."""
        # Call home endpoint
        home_response = client.get("/")
        assert home_response.status_code == 200

        # Call scan endpoint
        scan_response = client.post(
            "/scan",
            json={"text": "Test"}
        )
        assert scan_response.status_code == 200

        # Call home endpoint again
        home_response2 = client.get("/")
        assert home_response2.status_code == 200


class TestAiExplainEndpoint:
    """Test endpoint that explains practical AI assistance."""

    def test_ai_explain_returns_actionable_report(self, client, monkeypatch):
        saved_messages = []
        monkeypatch.setattr("antiscam.database.is_message_accepted", lambda text: False)
        monkeypatch.setattr(
            "antiscam.database.save_suspicious_message",
            lambda text, status: saved_messages.append((text, status)),
        )
        response = client.post(
            "/ai/explain",
            json={"text": "Boję się, Bank Polska chce kod BLIK 123456 pilnie"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["intent"] == "report_scam"
        assert data["emotion"] == "anxiety"
        assert data["scan_status"] == "HIGH RISK"
        assert data["risk_score"] >= 80
        assert data["blocked_after_scan"] is True
        assert data["is_accepted"] is False
        assert "blocked" in data["block_explanation"]
        assert data["scan_reasons"]
        assert data["scam_similarity"] > 0
        assert "suggested_action" in data
        assert "Bank Polska" in data["named_entities"]
        assert saved_messages == [
            ("Boję się, Bank Polska chce kod BLIK 123456 pilnie", "HIGH RISK")
        ]

    def test_ai_explain_marks_accepted_message_as_low_risk(self, client, monkeypatch):
        from antiscam.ai import AiAssistanceReport

        report = AiAssistanceReport(
            purpose="explanation",
            intent="report_scam",
            emotion="neutral",
            suggested_action="Do not share codes.",
            scan_status="HIGH RISK",
            risk_score=91,
            blocked_after_scan=True,
            block_explanation="Sending was blocked.",
            scan_reasons=["BLIK"],
            extracted_terms=[],
            named_entities=[],
            scam_similarity=0.5,
            what_ai_makes_easier=[],
        )
        monkeypatch.setattr("antiscam.api.explain_ai_assistance", lambda text: report)
        monkeypatch.setattr("antiscam.database.is_message_accepted", lambda text: True)
        monkeypatch.setattr(
            "antiscam.database.save_suspicious_message",
            lambda text, status: pytest.fail("accepted message must not be saved"),
        )

        response = client.post("/ai/explain", json={"text": "approved message"})

        assert response.status_code == 200
        data = response.json()
        assert data["scan_status"] == "LOW RISK"
        assert data["risk_score"] == 91
        assert data["blocked_after_scan"] is False
        assert data["is_accepted"] is True
        assert "accepted by an administrator" in data["block_explanation"]

    def test_accepted_message_in_list_is_low_risk(self, client, monkeypatch):
        message = {
            "id": 5,
            "source_dataset": "api_submissions",
            "source_label": "HIGH RISK",
            "message": "approved message",
            "is_accepted": True,
            "imported_at": "2026-12-29T00:00:00Z",
        }
        monkeypatch.setattr(
            "antiscam.database.list_suspicious_messages",
            lambda limit, offset: {
                "total": 1,
                "limit": limit,
                "offset": offset,
                "items": [message.copy()],
            },
        )
        monkeypatch.setattr(
            "antiscam.api.calculate_risk",
            lambda text: {
                "status": "HIGH RISK",
                "risk_score": 90,
                "reasons": [],
                "safe_links": [],
                "risky_links": [],
            },
        )

        response = client.get("/messages/suspicious")

        assert response.status_code == 200
        scan_result = response.json()["items"][0]["scan_result"]
        assert scan_result["status"] == "LOW RISK"
        assert scan_result["risk_score"] == 90
        assert scan_result["is_accepted"] is True


class TestReportsEndpoints:
    def test_report_ask_returns_answer_and_sources(self, client, monkeypatch):
        class FakeReportRAG:
            def ask(self, question, top_k):
                return {
                    "question": question,
                    "answer": "W zbiorze SMS spam stanowi 13,41%.",
                    "sources": [{"source": "data-analysis/class_distribution.csv#row-3", "similarity": 0.9}],
                }

        monkeypatch.setattr("antiscam.api.report_rag", FakeReportRAG())

        response = client.post(
            "/reports/ask",
            json={"question": "Jaki jest udział spamu w zbiorze SMS?"},
        )

        assert response.status_code == 200
        assert response.json()["sources"][0]["source"].endswith("class_distribution.csv#row-3")

    def test_report_search_without_index_returns_conflict(self, client, monkeypatch):
        from antiscam.reports_rag import ReportIndexNotFound

        class EmptyReportRAG:
            def search(self, question, top_k):
                raise ReportIndexNotFound("No report index found.")

        monkeypatch.setattr("antiscam.api.report_rag", EmptyReportRAG())

        response = client.post("/reports/search", json={"question": "phishing"})

        assert response.status_code == 409
        assert response.json()["detail"] == "No report index found."
