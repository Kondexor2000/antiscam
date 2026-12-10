from dataclasses import asdict

from fastapi import FastAPI, HTTPException, Query
from .models import Message, ReportQuestion
from .engine import calculate_risk
from .ai import explain_ai_assistance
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
    return calculate_risk(msg.text)


@app.post("/ai/explain")
def explain_ai_message(msg: Message):
    return explain_ai_assistance(msg.text)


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
            item["scan_result"] = calculate_risk(item["message"])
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
            "explanation": asdict(explain_ai_assistance(item["message"])),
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
