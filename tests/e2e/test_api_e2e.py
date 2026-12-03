"""End-to-end tests against a real uvicorn HTTP server."""

import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="module")
def api_url():
    port = find_free_port()
    base_url = f"http://127.0.0.1:{port}"
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "antiscam.api:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if process.poll() is not None:
                stdout, stderr = process.communicate()
                pytest.fail(
                    "Uvicorn exited before startup.\n"
                    f"stdout:\n{stdout}\nstderr:\n{stderr}"
                )
            try:
                response = httpx.get(f"{base_url}/", timeout=0.5)
                if response.status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.1)
        else:
            process.terminate()
            pytest.fail("Timed out waiting for the E2E API server")

        yield base_url
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


@pytest.fixture
def http_client(api_url):
    with httpx.Client(base_url=api_url, timeout=10.0) as client:
        yield client


class TestApiE2E:
    def test_home_endpoint_is_reachable_over_http(self, http_client):
        response = http_client.get("/")

        assert response.status_code == 200
        assert "AntiScam API is running" in response.json()["message"]

    def test_safe_message_has_low_risk_over_http(self, http_client):
        response = http_client.post(
            "/scan",
            json={"text": "Cześć, spotkamy się jutro o trzeciej."},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "LOW RISK"
        assert 0 <= data["risk_score"] < 50

    def test_scam_message_has_high_risk_over_http(self, http_client):
        response = http_client.post(
            "/scan",
            json={"text": "Pilnie wyślij kod BLIK 123456 i potwierdź teraz!"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "HIGH RISK"
        assert data["risk_score"] >= 80
        assert data["reasons"]

    def test_missing_text_is_rejected_over_http(self, http_client):
        response = http_client.post("/scan", json={})

        assert response.status_code == 422
        assert response.json()["detail"]

    def test_ai_explanation_contract_over_http(self, http_client):
        response = http_client.post(
            "/ai/explain",
            json={"text": "Boję się, Bank Polska chce kod BLIK 123456 natychmiast"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["intent"] == "report_scam"
        assert data["scan_status"] == "HIGH RISK"
        assert data["blocked_after_scan"] is True
        assert data["scan_reasons"]
        assert data["suggested_action"]
