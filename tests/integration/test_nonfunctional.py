"""Automated non-functional checks for the AntiScam API."""

import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from antiscam.api import app
from antiscam.reports_rag import OllamaError


@pytest.fixture
def client():
    return TestClient(app)


class TestPerformance:
    def test_scan_response_time_budget(self, client):
        durations = []

        for _ in range(30):
            started = time.perf_counter()
            response = client.post(
                "/scan",
                json={"text": "Pilnie wyślij kod BLIK 123456 i kliknij podejrzany link"},
            )
            durations.append(time.perf_counter() - started)
            assert response.status_code == 200

        durations.sort()
        p95 = durations[max(0, int(len(durations) * 0.95) - 1)]

        assert p95 < 1.0, f"95 percentil czasu odpowiedzi wynosi {p95:.3f}s"

    def test_concurrent_scans_are_isolated(self, client):
        payloads = [
            ("Cześć, spotykamy się jutro.", "LOW RISK"),
            ("Wyślij natychmiast kod BLIK 123456.", "HIGH RISK"),
            ("Kliknij https://g00gle.com/login.", "HIGH RISK"),
        ] * 8

        def run(payload):
            text, expected_status = payload
            response = client.post("/scan", json={"text": text})
            return response.status_code, response.json(), expected_status

        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(run, payloads))

        assert all(status_code == 200 for status_code, _, _ in results)
        for _, data, expected_status in results:
            assert data["status"] == expected_status
            assert 0 <= data["risk_score"] <= 100


class TestReliabilityAndAvailability:
    def test_repeated_scan_requests_do_not_fail(self, client):
        failures = []

        for index in range(100):
            response = client.post(
                "/scan",
                json={"text": f"Test niezawodności {index}: cześć, spotkamy się jutro"},
            )
            if response.status_code != 200:
                failures.append(response.status_code)

        assert failures == []

    @pytest.mark.parametrize("path", ["/", "/scan"])
    def test_core_endpoints_are_available(self, client, path):
        if path == "/":
            response = client.get(path)
        else:
            response = client.post(path, json={"text": "Cześć"})

        assert response.status_code == 200

    def test_optional_reports_service_failure_is_503(self, client, monkeypatch):
        def unavailable(*args, **kwargs):
            raise OllamaError("Ollama unavailable")

        monkeypatch.setattr(app.state, "report_rag", None, raising=False)
        monkeypatch.setattr(
            "antiscam.api.report_rag.search",
            unavailable,
        )

        response = client.post(
            "/reports/search",
            json={"question": "test", "top_k": 3},
        )

        assert response.status_code == 503

    def test_long_payload_is_bounded_and_processed(self, client):
        response = client.post(
            "/scan",
            json={"text": "bezpieczna wiadomość " * 500 + " BLIK 123456"},
        )

        assert response.status_code == 200
        data = response.json()
        assert 0 <= data["risk_score"] <= 100
