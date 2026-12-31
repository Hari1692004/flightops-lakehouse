import importlib

import pytest

from flightops import config


def test_unknown_table_format_is_rejected(monkeypatch):
    monkeypatch.setenv("TABLE_FORMAT", "csv")
    with pytest.raises(ValueError, match="TABLE_FORMAT"):
        importlib.reload(config)
    monkeypatch.undo()
    importlib.reload(config)
