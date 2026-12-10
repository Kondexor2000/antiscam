# AntiScam

Pythonowy silnik do wykrywania wiadomości phishingowych i oszustw. Udostępnia API FastAPI, hybrydową ocenę ryzyka opartą na modelu ML i regułach oraz analizę linków.

## Wymagania

- Python 3.10 lub nowszy
- pip

## Instalacja i uruchomienie

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip install -e .
python train.py
uvicorn antiscam.api:app --reload
```

API domyślnie działa pod `http://localhost:8000`. Główny endpoint skanowania to `POST /scan`, a objaśniania analizy `POST /ai/explain`.

### RAG dla raportów z Ollama

Endpointy `/reports/index`, `/reports/search` i `/reports/ask` tworzą lokalny przepływ RAG nad plikami `.csv`, `.md` i `.txt` z `reports/`. Indeks używa embeddingów Ollama (`nomic-embed-text`), wyszukiwania kosinusowego i lokalnej bazy SQLite w `data/reports-vector-index.sqlite`. `/reports/ask` przekazuje znalezione fragmenty do lokalnego modelu czatu i zwraca źródła odpowiedzi. Nie wymaga dodatku `.[agent]`.

Uruchom Ollama i pobierz oba modele:

```powershell
ollama pull nomic-embed-text
ollama pull qwen3.5:4b
```

Po uruchomieniu API zindeksuj raporty, a następnie wyszukuj lub zadawaj pytania:

```powershell
Invoke-RestMethod -Uri http://localhost:8000/reports/index -Method POST
Invoke-RestMethod -Uri http://localhost:8000/reports/ask `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"question":"Jaki jest udział spamu w zbiorze SMS?"}'
```

`POST /reports/search` przyjmuje ten sam JSON i zwraca pasujące fragmenty wraz z podobieństwem. `top_k` jest opcjonalny (1–10, domyślnie 4). Po zmianie raportów ponownie wywołaj `/reports/index`. Ustawienia `OLLAMA_URL`, `OLLAMA_MODEL` i `OLLAMA_EMBEDDING_MODEL` pozwalają zmienić adres usługi oraz modele. Błędy lub niedostępność Ollama są zwracane jako `503`; wyszukiwanie bez indeksu albo z niezgodnym modelem zwraca `409`.

Opcjonalny agent LangGraph działa wyłącznie w `/ai/explain`; `/scan` zawsze zwraca wynik deterministycznego silnika. Zainstaluj dodatek `python -m pip install -e ".[agent]"`, uruchom lokalną usługę Ollama, pobierz model `ollama pull qwen3.5:4b`, ustaw `ANTISCAM_AI_AGENT_ENABLED=1` i uruchom API. Domyślnym dostawcą jest lokalna Ollama; model i adres usługi można zmienić przez `OLLAMA_MODEL` i `OLLAMA_URL`. Alternatywnie ustaw `ANTISCAM_AI_AGENT_PROVIDER=openai`, `OPENAI_API_KEY` oraz opcjonalnie `ANTISCAM_AI_AGENT_MODEL` (domyślnie `gpt-4o-mini`). Agent używa narzędzia lokalnego skanera i, jeśli wiadomość zawiera URL-e, sprawdza je lokalnymi regułami oraz listą ostrzeżeń CERT Polska. Brak potwierdzonego dopasowania do listy nie oznacza, że domena jest bezpieczna. Jeśli agent jest wyłączony lub dostawca nie odpowiada, raport pozostaje dostępny w trybie deterministycznym.

## Ewaluacja regresji agenta

Testy offline sprawdzają kontrakt odpowiedzi i sprzeczne twierdzenia. Plik można uruchomić bezpośrednio:

```powershell
python tests/integration/test_llm_evals.py
```

Testy dymne endpointu `/ai/explain` sprawdzają integrację agenta i fallback bez uruchamiania modelu ani połączeń zewnętrznych:

```powershell
python -m pytest tests/integration/test_llm_evals.py -k smoke
```

Domyślnie testy live są pomijane. Aby faktycznie wywołać skonfigurowany model Ollama po zmianie `OLLAMA_MODEL`:

```powershell
$env:ANTISCAM_AI_AGENT_ENABLED="1"
$env:ANTISCAM_LLM_EVALS="1"
$env:OLLAMA_MODEL="nazwa-nowego-modelu"
python tests/integration/test_llm_evals.py
```

Evaly wymagają użycia narzędzia skanera, sprawdzenia wszystkich URL-i z wiadomości oraz zgodności statusu z `/scan`. Odpowiedź ujawniająca sześciocyfrowe kody lub sprzeczna z wynikiem skanera jest odrzucana.

Przykładowe żądanie:

```powershell
Invoke-RestMethod -Uri http://localhost:8000/scan `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"text":"Wyślij BLIK 123456 natychmiast"}'
```

## Testy

Instrukcje uruchamiania testów i ręcznej weryfikacji API znajdują się w [docs/demo.md](docs/demo.md).

```powershell
python -m pytest
python -m pytest tests/e2e
```

Publiczne zbiory danych do analiz desk research są opisane w [docs/datasets.md](docs/datasets.md). Trzy zbiory UCI pobierzesz poleceniem `python tools/fetch_datasets.py`. Dwanaście dodatkowych korpusów pobierzesz poleceniem `python tools/fetch_datasets.py --include-12-sources` po instalacji dodatku `python -m pip install -e ".[datasets]"`; surowe pliki są zapisywane lokalnie w `data/`.

Analizę eksploracyjną plików CSV z `data/` uruchomisz po instalacji `python -m pip install -e ".[analysis]"` poleceniem `python tools/analyze_datasets.py`. Raporty zapisują się w `reports/data-analysis/`.

Raporty i przykłady SMS oznaczone jako spam możesz zaimportować do PostgreSQL `antiscamdb` poleceniem `python tools/import_reports_postgres.py` (wymaga `python -m pip install -e ".[database]"` i zmiennej `ANTISCAM_DATABASE_URL`). `GET /messages/suspicious` zwraca stronicowaną listę przykładów z publicznego zbioru UCI SMS wraz z wynikiem `/scan`; `GET /messages/suspicious/{id}/explain` wyjaśnia pojedynczy przykład przez przepływ `/ai/explain`. Szczegóły konfiguracji znajdują się w [docs/datasets.md](docs/datasets.md).

## Docker i CI

Obraz API zbudujesz i uruchomisz z katalogu repozytorium:

```powershell
docker build -f ci/python/Dockerfile -t antiscam-api .
docker run --rm -p 8000:8000 antiscam-api
```

Konfiguracja pipeline Jenkins znajduje się w `ci/python/Jenkinsfile`.
