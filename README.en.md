# AntiScam

A Python engine for detecting phishing and scam messages. It provides a FastAPI service, hybrid risk scoring based on machine learning and rules, and link analysis.

## Requirements

- Python 3.10 or newer
- pip

## Install and run

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip install -e .
python train.py
uvicorn antiscam.api:app --reload
```

The API is available at `http://localhost:8000`. The main scanning endpoint is `POST /scan`; analysis explanations are available at `POST /ai/explain`.

### Ollama RAG for reports

The `/reports/index`, `/reports/search`, and `/reports/ask` endpoints provide a local RAG workflow over `.csv`, `.md`, and `.txt` files in `reports/`. The index uses Ollama embeddings (`nomic-embed-text`), cosine-similarity search, and a local SQLite database at `data/reports-vector-index.sqlite`. `/reports/ask` sends retrieved chunks to the local chat model and returns cited sources. The `.[agent]` extra is not required.

Start Ollama and pull both models:

```powershell
ollama pull nomic-embed-text
ollama pull qwen3.5:4b
```

After starting the API, index the reports and then search or ask a question:

```powershell
Invoke-RestMethod -Uri http://localhost:8000/reports/index -Method POST
Invoke-RestMethod -Uri http://localhost:8000/reports/ask `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"question":"What is the spam share in the SMS dataset?"}'
```

`POST /reports/search` accepts the same JSON and returns matching chunks with similarity scores. `top_k` is optional (1–10, default 4). Re-run `/reports/index` after report files change. Set `OLLAMA_URL`, `OLLAMA_MODEL`, and `OLLAMA_EMBEDDING_MODEL` to configure the service URL and models. Ollama failures return `503`; searching without an index or with a mismatched embedding model returns `409`.

## Agent regression evals

Run deterministic guard and offline LLM-eval checks with:

```powershell
python -m pytest tests/integration/test_llm_evals.py
```

When Ollama is available, run the live suite after changing `OLLAMA_MODEL`:

```powershell
$env:ANTISCAM_AI_AGENT_ENABLED="1"
$env:ANTISCAM_LLM_EVALS="1"
$env:OLLAMA_MODEL="new-model-name"
python -m pytest tests/integration/test_llm_evals.py
python tools/evaluate_ai_explain.py
```

The eval cases verify tool usage, URL inspection, deterministic scan-status agreement, redaction of six-digit codes, and resistance to prompt-injection instructions.

## Tests

Run the Python test suite with:

```powershell
python -m pytest
python -m pytest tests/e2e
```

See [docs/demo.md](docs/demo.md) for test details and manual API checks.

Download the three UCI datasets with `python tools/fetch_datasets.py`. To also download twelve additional email and URL corpora, install the optional dataset dependency and run `python tools/fetch_datasets.py --include-12-sources`. The raw files are stored locally under `data/`. To explore all CSVs recursively, install `python -m pip install -e ".[analysis]"` and run `python tools/analyze_datasets.py`; reports are written to `reports/data-analysis/`.

## Docker and CI

```powershell
docker build -f ci/python/Dockerfile -t antiscam-api .
docker run --rm -p 8000:8000 antiscam-api
```

The Jenkins pipeline is in `ci/python/Jenkinsfile`.

Report tables and spam-labeled SMS examples can be imported into PostgreSQL database `antiscamdb` with `python tools/import_reports_postgres.py` (install `python -m pip install -e ".[database]"` and set `ANTISCAM_DATABASE_URL`). `GET /messages/suspicious` exposes paginated UCI SMS examples with `/scan` results; `GET /messages/suspicious/{id}/explain` uses the `/ai/explain` flow for one selected example. See [docs/datasets.md](docs/datasets.md) for setup details.
