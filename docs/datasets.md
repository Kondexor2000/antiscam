# Publiczne zbiory danych do projektu AntiScam

Podstawowe zbiory pochodzą z [UCI Machine Learning Repository](https://archive.ics.uci.edu/); opcjonalne dodatkowe korpusy pochodzą z Zenodo. Można je wykorzystać do desk research, analizy statystycznej i eksperymentów z klasyfikacją spamu/phishingu. Pobieranie zapisuje dane i etykiety do CSV w `data/`; pliki nie są wymagane do uruchomienia API.

## Dostępne zbiory

| Zbiór | Rozmiar i zawartość | Zastosowanie w AntiScam | Źródło |
| --- | --- | --- | --- |
| SMS Spam Collection | 5 574 rekordy według UCI; eksportowany CSV ma 5 572 niepuste wiadomości SMS, etykiety spam/ham | Analiza treści wiadomości i punkt wyjścia do porównania słownika wiadomości spamowych z regułami skanera. Zbiór zawiera wiadomości angielskie, więc nie zastępuje walidacji polskich danych. | [UCI, DOI 10.24432/C5CC84](https://archive.ics.uci.edu/dataset/228/sms%2Bspam%2Bcollection) |
| Phishing Websites | 11 055 rekordów, 30 cech witryn, etykieta klasy | Statystyki cech phishingowych witryn i porównanie ich z analizą domen/linków w `antiscam/links.py`. | [UCI, DOI 10.24432/C51W2X](https://archive.ics.uci.edu/dataset/327/phishing) |
| PhiUSIIL Phishing URL (Website) | 235 795 rekordów: 134 850 legalnych i 100 945 phishingowych URL-i, 54 cechy | Większa próba do statystyk, korelacji i eksperymentów klasyfikacyjnych dotyczących URL-i. | [UCI, dataset 967](https://archive.ics.uci.edu/dataset/967/phiusiil%26) |

Wszystkie trzy rekordy UCI wskazują licencję **CC BY 4.0**. Przy publikacji analiz lub przetworzonych kopii podaj autorów i cytowanie wskazane na stronie danego zbioru. Zbiory są historyczne i nie powinny służyć jako aktualna lista aktywnych zagrożeń.

## Pobranie do `data/`

Z katalogu głównego projektu zainstaluj opcjonalny dodatek i uruchom pobieranie:

```powershell
python -m pip install -e ".[datasets]"
python tools/fetch_datasets.py
```

Skrypt korzysta z oficjalnego klienta `ucimlrepo` i zapisuje:

- `data/uci_sms_spam_collection.csv`
- `data/uci_phishing_websites.csv`
- `data/uci_phiusiil_phishing_url.csv`

Wymagane jest połączenie z internetem. Duży zbiór PhiUSIIL pobieraj tylko wtedy, gdy potrzebujesz większej próby; pozostałe dwa wystarczą do krótkiego ćwiczenia.

## Propozycje analiz

- policz udział klas spam/ham w SMS Spam Collection i porównaj wyniki dla wiadomości krótkich i długich;
- porównaj częstość podejrzanych sygnałów między etykietami, np. wzmianki o nagrodzie, pilności, płatności lub linku;
- dla zbiorów witryn policz rozkłady wybranych cech oraz ich zależność od etykiety phishingowej;
- porównaj mały i duży zbiór URL-i, sprawdzając, czy rozkłady klas i cech są podobne;
- jawnie opisz ograniczenia: język i wiek SMS-ów, sposób zebrania próby oraz to, że cechy datasetu nie są równoważne bieżącej skuteczności produkcyjnego filtra.

## 12 dodatkowych źródeł danych

Opcja `--include-12-sources` pobiera dwanaście dodatkowych plików CSV do `data/external/`. Jedenaście korpusów wiadomości e-mail pochodzi z otwartego rekordu [Phishing Email Curated Datasets (Zenodo 8339691)](https://zenodo.org/records/8339691), a zbiór URL-i z [EdgePhish-5G (Zenodo 19371661)](https://zenodo.org/records/19371661). Oba rekordy deklarują licencję CC BY 4.0. Pliki są zachowywane osobno, ponieważ różnią się pochodzeniem, okresem, definicją klas i sposobem zebrania; nie należy ich scalać w jeden zbiór.

| # | Plik w `data/external/` | Zawartość źródłowa | Źródło |
| --- | --- | --- | --- |
| 1 | `nigerian_5.csv` | Korpus Nigerian fraud | [Zenodo 8339691](https://zenodo.org/records/8339691) |
| 2 | `enron.csv` | Wiadomości Enron | [Zenodo 8339691](https://zenodo.org/records/8339691) |
| 3 | `spamassassin.csv` | Korpus SpamAssassin | [Zenodo 8339691](https://zenodo.org/records/8339691) |
| 4 | `trec_07.csv` | Korpus TREC 2007 | [Zenodo 8339691](https://zenodo.org/records/8339691) |
| 5 | `trec_05.csv` | Korpus TREC 2005 | [Zenodo 8339691](https://zenodo.org/records/8339691) |
| 6 | `ceas_08.csv` | Korpus CEAS 2008 | [Zenodo 8339691](https://zenodo.org/records/8339691) |
| 7 | `nazario.csv` | Korpus phishingowy Nazario | [Zenodo 8339691](https://zenodo.org/records/8339691) |
| 8 | `ling.csv` | Korpus Ling-Spam | [Zenodo 8339691](https://zenodo.org/records/8339691) |
| 9 | `nazario_5.csv` | Dodatkowy plik Nazario z rekordu | [Zenodo 8339691](https://zenodo.org/records/8339691) |
| 10 | `trec_06.csv` | Korpus TREC 2006 | [Zenodo 8339691](https://zenodo.org/records/8339691) |
| 11 | `nigerian_fraud.csv` | Korpus Nigerian Fraud | [Zenodo 8339691](https://zenodo.org/records/8339691) |
| 12 | `edgephish_balanced_urls.csv` | Zrównoważony zbiór phishingowych i legalnych URL-i | [Zenodo 19371661](https://zenodo.org/records/19371661) |

Pierwszych jedenaście plików jest opublikowanych w jednym rekordzie Zenodo i może zawierać nakładające się przykłady lub wspólne pochodzenie. „12 źródeł” oznacza tu 12 odrębnych wejściowych plików danych, a nie 12 niezależnych publikacji naukowych. Raporty analizują każdy plik osobno i zachowują oryginalne kody klas; ich znaczenie trzeba sprawdzić w źródłowej dokumentacji. W aktualnych raportach `nazario.csv` i `nigerian_fraud.csv` zawierają tylko jedną klasę, więc nie nadają się do szacowania podziału spam/ham ani do oceny dyskryminacji modelu. Korpusy e-mail mogą zawierać dane osobowe i treści phishingowe; nie otwieraj odnośników z wiadomości.

Pobranie trzech zbiorów UCI i dodatkowych 12 plików:

```powershell
python -m pip install -e ".[datasets,analysis]"
python tools/fetch_datasets.py --include-12-sources
python tools/analyze_datasets.py
```

Opcja obejmująca dodatkowe źródła pobiera kilkaset MB danych. Surowe pliki w `data/external/` są pomijane przez Git ze względu na rozmiar; skrypt pobiera je ponownie na żądanie. `analyze_datasets.py` przeszukuje katalog `data/` rekurencyjnie i zapisuje tabele CSV do `reports/data-analysis/`.

Zbiory witryn/URL-i zawierają gotowe cechy tabelaryczne. Nie są bezpośrednim materiałem uczącym obecnego tekstowego modelu TF-IDF; służą do analiz statystycznych lub do osobnego eksperymentu z modelem klasyfikacji URL-i.

## Automatyczna analiza eksploracyjna

Aby przeanalizować wszystkie pliki CSV w `data/` i jego podkatalogach, zainstaluj pandas i uruchom skrypt z katalogu projektu:

```powershell
python -m pip install -e ".[analysis]"
python tools/analyze_datasets.py
```

Raporty CSV powstaną w `reports/data-analysis/`: podsumowanie zbiorów, profil kolumn, statystyki cech numerycznych i rozkłady rozpoznanych etykiet (`label`, `result`, `class`, `target` oraz popularne warianty nazw etykiet). Dla kolumn tekstowych, takich jak `text`, `message`, `sms`, `url`, `email text` i `body`, skrypt podaje również długości treści. Katalogi można zmienić przez `--data-dir` i `--output-dir`. Analiza jest eksploracyjna — nie trenuje ani nie ocenia modelu.

## PostgreSQL i przykłady podejrzanych wiadomości

Raporty agregujące z `reports/` nie zawierają treści wiadomości. Importer zapisuje cztery raporty CSV i raport ewaluacji JSON do schematu `antiscam_import` w bazie `antiscamdb`. Osobno pobiera oznaczone jako `spam` wiadomości z publicznego `uci_sms_spam_collection.csv` do tabeli `antiscam_import.suspicious_messages`. Ryzykowne wiadomości wysłane do `POST /scan` lub `POST /ai/explain` są również zapisywane w tej tabeli jako `api_submissions` (etykieta `MEDIUM RISK` lub `HIGH RISK`); dokładna treść już obecna w tabeli nie jest dodawana ponownie. Zapis obejmuje treść wiadomości użytkownika. Kolumna `is_accepted` służy administratorowi do akceptowania treści, np. `UPDATE antiscam_import.suspicious_messages SET is_accepted = TRUE WHERE message = 'dokładna treść wiadomości';`. Dla zaakceptowanej wiadomości API zwraca `LOW RISK`, zachowując pierwotny `risk_score`, i nie dodaje jej ponownie jako ryzykownej. API udostępnia rekordy stronicowaną listą `GET /messages/suspicious`.

Utwórz bazę (jeśli jeszcze nie istnieje), zainstaluj opcjonalne zależności bazy i zapisz połączenie w pliku `.env` w katalogu `outputs/antiscam`. Plik jest ignorowany przez Git:

```powershell
psql -U postgres -c "CREATE DATABASE antiscamdb;"
python -m pip install -e ".[database]"
```

W `.env` ustaw `ANTISCAM_DATABASE_URL` w formacie `postgresql://ROLE:HASLO@127.0.0.1:5432/antiscamdb?sslmode=disable`, zastępując `ROLE` i `HASLO` danymi roli PostgreSQL. Tego trybu używaj tylko do lokalnego serwera na `127.0.0.1`, który nie obsługuje SSL. Zaimporter i API ładują plik automatycznie; zmienna środowiskowa już ustawiona w procesie ma pierwszeństwo. Serwer nadal musi zezwalać na połączenie bez TLS: administrator PostgreSQL powinien dodać do `pg_hba.conf` dopasowaną regułę `host` dla bazy `antiscamdb`, roli aplikacji i adresu `127.0.0.1/32`, używając `scram-sha-256`, a następnie przeładować konfigurację. Jeśli łączysz się zdalnie lub serwer wymaga szyfrowania, skonfiguruj SSL po stronie PostgreSQL i użyj `sslmode=require` zamiast wyłączać SSL. Nie otwieraj dostępu dla wszystkich hostów ani użytkowników.

Jeśli lokalne zbiory lub raporty nie istnieją, pobierz/przygotuj je zgodnie z instrukcjami powyżej, a następnie zaimportuj:

```powershell
python tools/import_reports_postgres.py
uvicorn antiscam.api:app --reload
Invoke-RestMethod -Uri "http://localhost:8000/messages/suspicious?limit=20&offset=0"
```

Jeśli tabela `antiscam_import.suspicious_messages` była już utworzona wcześniej, dodaj flagę akceptacji bez ponownego importowania danych:

```powershell
psql -U postgres -d antiscamdb -c "ALTER TABLE antiscam_import.suspicious_messages ADD COLUMN IF NOT EXISTS is_accepted BOOLEAN NOT NULL DEFAULT FALSE;"
```

Skrypt PowerShell sprawdzający zgodność listy z `/scan` i `/ai/explain` uruchamiaj bezpośrednio, nie przez Pythona:

```powershell
.\tools\check_postgres_api.ps1
```

Importer odświeża własne tabele w `antiscam_import`; nie usuwa innych schematów ani tabel. Lista zawiera źródło, etykietę, treść oraz bieżący wynik lokalnego `/scan` dla każdego przykładu. Endpoint `/messages/suspicious/{id}/explain` uruchamia dla pojedynczej pozycji ten sam przepływ wyjaśniania co `/ai/explain`, na żądanie. Etykieta ze zbioru i wynik skanera są oddzielnymi informacjami; rozbieżności nie są automatycznie rozstrzygane. Wywołania `/scan` i `/ai/explain` dla wiadomości ryzykownych wymagają działającego PostgreSQL i wykonania importu; w przypadku problemu z zapisem zwracają HTTP 503.
