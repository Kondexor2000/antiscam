from dataclasses import asdict, replace

from fastapi import FastAPI, HTTPException, Query
from .models import Message, ReportQuestion
from .engine import calculate_risk
from .ai import AiAssistanceReport, explain_ai_assistance
from .reports_rag import (
    OllamaError,
    ReportIndexModelMismatch,
    ReportIndexNotFound,
    ReportRAG,
)

app = FastAPI()
report_rag = ReportRAG()


@app.get("/")
def home():
    return {"message": "AntiScam API is running"}


@app.post("/scan")
def scan_message(msg: Message):
    result = calculate_risk(msg.text)
    accepted = _check_and_save_risky_message(msg.text, result["status"])
    if accepted:
        result["status"] = "LOW RISK"
    result["is_accepted"] = accepted
    return result


@app.post("/ai/explain")
def explain_ai_message(msg: Message):
    report = explain_ai_assistance(msg.text)
    accepted = _check_and_save_risky_message(msg.text, report.scan_status)
    return _format_explanation(report, accepted)


def _check_and_save_risky_message(text: str, status: str) -> bool:
    if status == "LOW RISK":
        return False

    try:
        from .database import is_message_accepted, save_suspicious_message
        import psycopg
    except ImportError as error:
        raise HTTPException(
            status_code=503,
            detail="Install the optional database dependency with pip install -e \".[database]\".",
        ) from error

    try:
        if is_message_accepted(text):
            return True
        save_suspicious_message(text, status)
        return False
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except psycopg.Error as error:
        raise HTTPException(
            status_code=503,
            detail="PostgreSQL is unavailable or not initialized. Run the report import script first.",
        ) from error


def _format_explanation(
    report: AiAssistanceReport, accepted: bool
) -> AiAssistanceReport:
    if accepted:
        return replace(
            report,
            scan_status="LOW RISK",
            blocked_after_scan=False,
            block_explanation=(
                "This message was accepted by an administrator. The calculated risk score "
                "and scan reasons are preserved."
            ),
            is_accepted=True,
        )
    return replace(report, is_accepted=False)


@app.get("/messages/suspicious")
def list_suspicious_messages(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    """List labeled suspicious-message samples imported into PostgreSQL."""
    try:
        from .database import list_suspicious_messages as fetch_messages
        import psycopg
    except ImportError as error:
        raise HTTPException(
            status_code=503,
            detail="Install the optional database dependency with pip install -e \".[database]\".",
        ) from error

    try:
        result = fetch_messages(limit=limit, offset=offset)
        for item in result["items"]:
            scan_result = calculate_risk(item["message"])
            accepted = item["is_accepted"]
            if accepted:
                scan_result["status"] = "LOW RISK"
            scan_result["is_accepted"] = accepted
            item["scan_result"] = scan_result
        return result
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except psycopg.Error as error:
        raise HTTPException(
            status_code=503,
            detail="PostgreSQL is unavailable or not initialized. Run the report import script first.",
        ) from error


@app.get("/messages/suspicious/{message_id}/explain")
def explain_suspicious_message(message_id: int):
    """Run the same AI explanation flow as /ai/explain for a listed sample."""
    try:
        from .database import get_suspicious_message
        import psycopg
    except ImportError as error:
        raise HTTPException(
            status_code=503,
            detail="Install the optional database dependency with pip install -e \".[database]\".",
        ) from error

    try:
        item = get_suspicious_message(message_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Suspicious message not found.")
        return {
            "id": item["id"],
            "source_dataset": item["source_dataset"],
            "source_label": item["source_label"],
            "explanation": asdict(
                _format_explanation(
                    explain_ai_assistance(item["message"]),
                    item["is_accepted"],
                )
            ),
        }
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except psycopg.Error as error:
        raise HTTPException(
            status_code=503,
            detail="PostgreSQL is unavailable or not initialized. Run the report import script first.",
        ) from error


@app.post("/reports/index")
def index_reports():
    try:
        return report_rag.index_reports()
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except OllamaError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.post("/reports/search")
def search_reports(request: ReportQuestion):
    try:
        results = report_rag.search(request.question, request.top_k)
    except ReportIndexNotFound as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except ReportIndexModelMismatch as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except OllamaError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return {
        "question": request.question,
        "results": [
            {
                "source": result.source,
                "content": result.content,
                "similarity": result.similarity,
            }
            for result in results
        ],
    }


@app.post("/reports/ask")
def ask_reports(request: ReportQuestion):
    try:
        return report_rag.ask(request.question, request.top_k)
    except ReportIndexNotFound as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except ReportIndexModelMismatch as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except OllamaError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
