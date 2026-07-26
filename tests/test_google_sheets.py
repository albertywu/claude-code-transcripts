"""Tests for scripts/google_sheets.py.

The script uses lazy imports for the Google API client libraries, so these
tests exercise its logic with mock service objects and no network access.
"""

import importlib.util
from pathlib import Path
from unittest.mock import MagicMock

SCRIPT_PATH = Path(__file__).parent.parent / "scripts" / "google_sheets.py"

spec = importlib.util.spec_from_file_location("google_sheets", SCRIPT_PATH)
gs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gs)


def test_parse_rows_splits_csv_lines():
    assert gs.parse_rows(["a,b,c", "d,e,f"]) == [["a", "b", "c"], ["d", "e", "f"]]


def test_parse_rows_handles_quoted_commas():
    assert gs.parse_rows(['x,"y,z"']) == [["x", "y,z"]]


def test_create_spreadsheet_returns_id_and_url():
    service = MagicMock()
    service.spreadsheets.return_value.create.return_value.execute.return_value = {
        "spreadsheetId": "abc123",
        "spreadsheetUrl": "https://docs.google.com/spreadsheets/d/abc123/edit",
    }
    result = gs.create_spreadsheet(service, "My Sheet")
    service.spreadsheets.return_value.create.assert_called_once_with(
        body={"properties": {"title": "My Sheet"}}
    )
    assert result["spreadsheetId"] == "abc123"


def test_append_rows_calls_values_append():
    service = MagicMock()
    gs.append_rows(service, "abc123", [["a", "b"]])
    service.spreadsheets.return_value.values.return_value.append.assert_called_once_with(
        spreadsheetId="abc123",
        range="A1",
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body={"values": [["a", "b"]]},
    )


def test_update_range_calls_values_update():
    service = MagicMock()
    gs.update_range(service, "abc123", "Sheet1!B2", [["new value"]])
    service.spreadsheets.return_value.values.return_value.update.assert_called_once_with(
        spreadsheetId="abc123",
        range="Sheet1!B2",
        valueInputOption="USER_ENTERED",
        body={"values": [["new value"]]},
    )


def test_read_range_returns_values():
    service = MagicMock()
    service.spreadsheets.return_value.values.return_value.get.return_value.execute.return_value = {
        "values": [["a", "b"]]
    }
    assert gs.read_range(service, "abc123", "A1:B1") == [["a", "b"]]


def test_read_range_returns_empty_list_when_no_values():
    service = MagicMock()
    service.spreadsheets.return_value.values.return_value.get.return_value.execute.return_value = (
        {}
    )
    assert gs.read_range(service, "abc123", "A1:B1") == []
