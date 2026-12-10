from tools import import_reports_postgres


class FakeCursor:
    def __init__(self):
        self.executemany_calls = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def executemany(self, query, values):
        self.executemany_calls.append((query, values))


class FakeConnection:
    def __init__(self):
        self.executed = []
        self.fake_cursor = FakeCursor()

    def execute(self, query, params=None):
        self.executed.append((query, params))

    def cursor(self):
        return self.fake_cursor


def test_import_csv_uses_cursor_executemany(tmp_path, monkeypatch):
    reports_dir = tmp_path / "reports"
    data_dir = reports_dir / "data-analysis"
    data_dir.mkdir(parents=True)
    (data_dir / "numeric_summary.csv").write_text(
        "dataset,feature,count,mean,std,min,25%,50%,75%,max\n"
        "sms.csv,length,2,10,2,8,9,10,11,12\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(import_reports_postgres, "REPORTS_DIR", reports_dir)
    connection = FakeConnection()

    imported = import_reports_postgres._import_csv(connection, "numeric_summary")

    assert imported == 1
    query, values = connection.fake_cursor.executemany_calls[0]
    assert '"25%%"' in query
    assert '"50%%"' in query
    assert '"75%%"' in query
    assert values == [("sms.csv", "length", 2, 10, 2, 8, 9, 10, 11, 12)]


def test_import_suspicious_sms_uses_cursor_executemany(tmp_path, monkeypatch):
    sms_dataset = tmp_path / "sms.csv"
    sms_dataset.write_text(
        "label,text\nspam,urgent message\nham,ordinary message\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(import_reports_postgres, "SMS_DATASET", sms_dataset)
    connection = FakeConnection()

    imported = import_reports_postgres._import_suspicious_sms(connection)

    assert imported == 1
    assert connection.fake_cursor.executemany_calls[0][1] == [
        ("sms.csv", "spam", "urgent message")
    ]
