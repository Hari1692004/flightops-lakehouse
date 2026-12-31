import io
import zipfile

import pytest

from flightops import config
from flightops.ingestion import bts


@pytest.fixture
def raw(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RAW", tmp_path)
    monkeypatch.setattr(bts.time, "sleep", lambda _: None)
    return tmp_path


def zipped(text):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("flights.csv", text)
    return buf.getvalue()


def test_month_range_crosses_years():
    assert bts.month_range("2024-11", "2025-02") == [(2024, 11), (2024, 12), (2025, 1), (2025, 2)]
    with pytest.raises(ValueError):
        bts.month_range("2025-02", "2025-01")


def test_downloads_once_then_skips(raw, monkeypatch):
    calls = []

    def fake(url, timeout):
        calls.append(url)
        return io.BytesIO(zipped("a,b"))

    monkeypatch.setattr(bts.urllib.request, "urlopen", fake)
    bts.fetch_month(2025, 1)
    assert bts.fetch_month(2025, 1) == "already here"
    assert len(calls) == 1
    assert (raw / "year=2025" / "month=1" / "flights.csv").read_text() == "a,b"


def test_broken_download_leaves_no_file(raw, monkeypatch):
    monkeypatch.setattr(bts.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"not a zip"))
    with pytest.raises(RuntimeError, match="2025-01"):
        bts.fetch_month(2025, 1)
    assert list((raw / "year=2025" / "month=1").iterdir()) == []
