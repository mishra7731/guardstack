from contextlib import nullcontext
from pathlib import Path
from unittest.mock import Mock

import httpx
import pytest
from typer.testing import CliRunner

from guardstack.jobguard import cli

runner = CliRunner()


def test_greenhouse_command_fetches_parses_and_upserts(monkeypatch):
    marker = object()
    raw = {"jobs": [{"id": "1"}, {"id": "2"}, {"id": "3"}]}
    monkeypatch.setattr(cli.greenhouse, "fetch_raw", lambda board: raw)
    monkeypatch.setattr(
        cli.greenhouse, "parse", lambda raw, board: [raw, board]
    )
    monkeypatch.setattr(cli, "get_conn", lambda: nullcontext(marker))
    upsert_calls = []
    monkeypatch.setattr(
        cli,
        "upsert_postings",
        lambda conn, postings: upsert_calls.append((conn, postings)) or 2,
    )

    result = runner.invoke(cli.app, ["ingest", "greenhouse", "ScaleAI"])

    assert result.exit_code == 0
    assert "Saved 2 of 3 Greenhouse postings for scaleai." in result.output
    assert upsert_calls == [(marker, [raw, "ScaleAI"])]


def test_greenhouse_http_error_exits_cleanly(monkeypatch):
    request = httpx.Request("GET", "https://x")
    response = httpx.Response(404, request=request)
    error = httpx.HTTPStatusError("x", request=request, response=response)
    monkeypatch.setattr(cli.greenhouse, "fetch_raw", Mock(side_effect=error))

    result = runner.invoke(cli.app, ["ingest", "greenhouse", "scaleaii"])

    assert result.exit_code == 1
    assert "Could not fetch Greenhouse board 'scaleaii': HTTP 404" in result.output


def test_lever_command_fetches_parses_and_upserts(monkeypatch):
    marker = object()
    raw = [{"id": "1"}, {"id": "2"}, {"id": "3"}]
    monkeypatch.setattr(cli.lever, "fetch_raw", lambda company: raw)
    monkeypatch.setattr(cli.lever, "parse", lambda raw, company: [company])
    monkeypatch.setattr(cli, "get_conn", lambda: nullcontext(marker))
    monkeypatch.setattr(cli, "upsert_postings", lambda conn, postings: len(postings))

    result = runner.invoke(cli.app, ["ingest", "lever", "DeleteMe"])

    assert result.exit_code == 0
    assert "Saved 1 of 3 Lever postings for deleteme." in result.output


def test_lever_http_error_exits_cleanly(monkeypatch):
    request = httpx.Request("GET", "https://x")
    response = httpx.Response(404, request=request)
    error = httpx.HTTPStatusError("x", request=request, response=response)
    monkeypatch.setattr(cli.lever, "fetch_raw", Mock(side_effect=error))

    result = runner.invoke(cli.app, ["ingest", "lever", "unknown"])

    assert result.exit_code == 1
    assert "Could not fetch Lever board 'unknown': HTTP 404" in result.output


def test_load_bank_command_defaults_to_experience_bank(monkeypatch):
    marker = object()
    read_paths = []
    monkeypatch.setattr(
        cli, "read_bank", lambda path: read_paths.append(path) or ["item"]
    )
    monkeypatch.setattr(cli, "get_conn", lambda: nullcontext(marker))
    monkeypatch.setattr(cli, "upsert_items", lambda conn, items: len(items))

    result = runner.invoke(cli.app, ["load-bank"])

    assert result.exit_code == 0
    assert read_paths == [Path("experience/bank.yaml")]
    assert "Loaded 1 experience items." in result.output


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (FileNotFoundError("missing bank"), "missing bank"),
        (ValueError("Invalid ExperienceItem id 'bad-01'"), "bad-01"),
    ],
)
def test_load_bank_errors_exit_cleanly(monkeypatch, error, message):
    monkeypatch.setattr(cli, "read_bank", Mock(side_effect=error))

    result = runner.invoke(cli.app, ["load-bank", "missing.yaml"])

    assert result.exit_code == 1
    assert message in result.output


def test_stats_prints_company_and_item_counts(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.results = [
                [("deleteme", 8), ("scaleai", 161)],
                [(36,)],
            ]

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def execute(self, query):
            self.query = query

        def fetchall(self):
            return self.results.pop(0)

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def cursor(self):
            return FakeCursor()

    monkeypatch.setattr(cli, "get_conn", FakeConnection)

    result = runner.invoke(cli.app, ["stats"])

    assert result.exit_code == 0
    assert "deleteme: 8" in result.output
    assert "scaleai: 161" in result.output
    assert "Experience items: 36" in result.output
