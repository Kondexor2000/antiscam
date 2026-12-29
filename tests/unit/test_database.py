from antiscam import database


class FakeConnection:
    def __init__(self, existing=None, inserted=None):
        self.existing = existing
        self.inserted = inserted
        self.queries = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, query, params=None):
        self.queries.append((query, params))
        if "SELECT EXISTS" in query:
            return FakeResult({"is_accepted": self.existing is not None})
        if "SELECT 1 FROM antiscam_import.suspicious_messages" in query:
            return FakeResult(self.existing)
        if "INSERT INTO antiscam_import.suspicious_messages" in query:
            return FakeResult(self.inserted)
        return FakeResult(None)


class FakeResult:
    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row


def test_is_message_accepted_returns_database_flag(monkeypatch):
    connection = FakeConnection(existing={"is_accepted": True})
    monkeypatch.setattr(database, "connect", lambda: connection)

    assert database.is_message_accepted("known message") is True
    assert connection.queries[0][1] == ("known message",)


def test_save_suspicious_message_skips_existing_message(monkeypatch):
    connection = FakeConnection(existing={"?column?": 1})
    monkeypatch.setattr(database, "connect", lambda: connection)

    saved = database.save_suspicious_message("BLIK 123456", "HIGH RISK")

    assert saved is False
    assert not any("INSERT INTO" in query for query, _ in connection.queries)


def test_save_suspicious_message_inserts_new_message(monkeypatch):
    connection = FakeConnection(inserted={"id": 42})
    monkeypatch.setattr(database, "connect", lambda: connection)

    saved = database.save_suspicious_message("BLIK 123456", "HIGH RISK")

    assert saved is True
    insert_query, params = next(
        (query, params)
        for query, params in connection.queries
        if "INSERT INTO" in query
    )
    assert "ON CONFLICT (source_dataset, message) DO NOTHING" in insert_query
    assert params == ("HIGH RISK", "BLIK 123456")
