# Raport QA — AntiScam

**Data:** 2026-12-03  
**Zakres:** testy regresji projektu i demonstracyjny endpoint `POST /ai/explain`  
**Środowisko:** Python 3.13.9, pytest 9.1.1

## Podsumowanie

**Wynik: warunkowo pozytywny.** W uruchomieniu odnotowanym poniżej zestaw
testów zakończył się powodzeniem. W późniejszej próbie ujawniła się jednak
niezgodność jednego testu asynchronicznego z backendem Trio; pełny zestaw nie
został potwierdzony w tym środowisku. Endpoint z przykładu w `docs/demo.md`
zwrócił poprawną odpowiedź `200`, sklasyfikował wiadomość jako `HIGH RISK`
(100/100) i zablokował wysyłkę.

Nie jest to certyfikacja jakości modelu produkcyjnego: testy live LLM nie zostały
uruchomione, a ładowany artefakt ML zgłosił niezgodność wersji scikit-learn.

## Wyniki

| Weryfikacja | Wynik |
|---|---|
| `python -m pytest -q` | Uruchomienie odnotowane 2026-12-03: **197 zaliczonych, 4 pominięte**, 0 niepowodzeń; 6,94 s. W późniejszej próbie test linków zawiódł pod backendem Trio. |
| Przykładowe żądanie `POST /ai/explain` z demo | **200 OK**, `HIGH RISK`, `blocked_after_scan: true`, wynik 100 |
| Testy jednostkowe, integracyjne i E2E | Zaliczone w ramach pełnego zestawu |

Przykładowe żądanie zostało sprawdzone przez lokalny `TestClient`. Pełny zestaw
zawiera także testy E2E uruchamiające serwer Uvicorn i wykonujące żądania HTTP.

## Zakres automatycznych testów

Zestaw obejmuje m.in. klasyfikację wiadomości i ryzyka, normalizację,
analizę linków, kontrakty API, objaśnianie wyniku, raporty/RAG, akceptacyjne
scenariusze biznesowe oraz wybrane testy wydajności, współbieżności
i niezawodności.

## Uwagi i ograniczenia

1. **Niezgodność wersji artefaktu ML — do wyjaśnienia przed oceną jakości
   predykcji.** Podczas testów pojawił się `RuntimeWarning`: zapisany model
   powstał z inną wersją scikit-learn niż środowisko uruchomieniowe; predykcje
   mogą być niewiarygodne. Zgodnie z komunikatem aplikacji należy odtworzyć
   artefakt poleceniem `python train.py` w docelowym środowisku i ponownie
   uruchomić testy.
2. **Cztery testy live LLM pominięte.** Wymagają jawnego włączenia
   `ANTISCAM_LLM_EVALS=1` oraz skonfigurowanego dostawcy/modelu. Wynik nie
   potwierdza zachowania rzeczywistego agenta z Ollama ani OpenAI.
3. **Ostrzeżenie zależności:** Starlette zgłosił `PendingDeprecationWarning`
   dotyczący importu `multipart`. Nie spowodowało to błędów testów.
4. **Ryzyko błędów wynikających z aktualizacji.** Część zależności
   w `pyproject.toml` nie ma ograniczonej wersji, a repozytorium nie posiada
   pełnego lockfile'u. Aktualizacja FastAPI/Starlette, Pydantic, scikit-learn
   lub LangChain może zmienić API, sposób serializacji artefaktu ML albo
   zachowanie testów i agentów. Przed wdrożeniem aktualizacji należy ustalić
   wersje zależności, odtworzyć model w docelowym środowisku i ponownie
   uruchomić pełny zestaw testów oraz testy live LLM.
5. **Niezgodność testu asynchronicznego z backendem Trio.** W późniejszej
   próbie `tests/unit/test_links.py::TestExternalWarningLists::test_check_external_warning_lists_with_injected_fetcher`
   zawiódł dla backendu `[trio]`. Test jest oznaczony `@pytest.mark.anyio`,
   a `check_external_warning_lists` w `antiscam/links.py` używa
   `asyncio.gather`, który wymaga backendu asyncio. W zgłoszonym środowisku
   były zainstalowane AnyIO 4.12.1 i Trio 0.35.0; `requirements-dev.txt` nie
   przypina tych pakietów, więc dostępne backendy mogą zależeć od środowiska.
   Nie ustalono, która konkretna instalacja lub aktualizacja ujawniła problem.
   Przed uruchamianiem CI na GitHubie należy albo jawnie ograniczyć ten test do
   asyncio, albo dostosować implementację do obsługi Trio, a następnie ponownie
   uruchomić testy w środowisku CI.

## Wniosek

Wyniki z 2026-12-03 oraz demonstracyjny, deterministyczny przepływ
`/ai/explain` są pozytywne, ale nie potwierdzają przejścia pełnego zestawu
testów w środowisku udostępniającym backend Trio. Przed wdrożeniem CI na
GitHubie należy rozstrzygnąć konfigurację backendu i ponownie uruchomić testy.
Przed potwierdzeniem jakości modelu lub rzeczywistego agenta należy także
odtworzyć model ML i uruchomić testy live LLM w skonfigurowanym środowisku.
