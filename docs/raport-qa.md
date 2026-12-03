# Raport QA — AntiScam

**Data:** 2026-12-03  
**Zakres:** testy regresji projektu i demonstracyjny endpoint `POST /ai/explain`  
**Środowisko:** Python 3.13.9, pytest 9.1.1

## Podsumowanie

**Wynik: warunkowo pozytywny.** Pełny dostępny zestaw testów zakończył się
powodzeniem. Endpoint z przykładu w `docs/demo.md` zwrócił poprawną odpowiedź
`200`, sklasyfikował wiadomość jako `HIGH RISK` (100/100) i zablokował wysyłkę.

Nie jest to certyfikacja jakości modelu produkcyjnego: testy live LLM nie zostały
uruchomione, a ładowany artefakt ML zgłosił niezgodność wersji scikit-learn.

## Wyniki

| Weryfikacja | Wynik |
|---|---|
| `python -m pytest -q` | **197 zaliczonych, 4 pominięte**, 0 niepowodzeń; 6,94 s |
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

## Wniosek

Zestaw jest wystarczający do pozytywnej oceny bieżącej regresji i
demonstracyjnego, deterministycznego przepływu `/ai/explain`. Przed
potwierdzeniem jakości modelu lub rzeczywistego agenta należy odtworzyć model
ML i uruchomić testy live LLM w skonfigurowanym środowisku.
