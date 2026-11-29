"""Foundry project retries respect request safety and the server's backoff."""

import pytest

from reliability_evaluators.foundry import project as project_module
from reliability_evaluators.foundry.project import FoundryProject, FoundryRequestError
from reliability_evaluators.foundry.requests import Answer


@pytest.mark.parametrize("status", [429, 502, 503, 504])
def test_transient_get_answers_are_retried_with_bounded_backoff(monkeypatch, status):
    answers = iter([Answer(status, "temporary"), Answer(status, "temporary"), Answer(200, '{"ok": true}')])
    sent = []
    delays = []
    monkeypatch.setattr(project_module, "send", lambda *args, **kwargs: sent.append(args[0]) or next(answers))
    monkeypatch.setattr(project_module.time, "sleep", delays.append)
    project = FoundryProject("https://example.test/project", credential=lambda: "test-token")

    assert project.request("GET", "/run") == {"ok": True}
    assert sent == ["GET", "GET", "GET"]
    assert delays == [5, 10]


@pytest.mark.parametrize(
    ("retry_after", "delay"),
    [
        ("7", 7),
        ("0", 0),
        ("Wed, 01 Jan 2025 00:00:12 GMT", 12),
        ("not-a-date", 5),
    ],
)
def test_retry_after_seconds_and_http_dates_are_honored(monkeypatch, retry_after, delay):
    answers = iter([Answer(429, "busy", {"retry-after": retry_after}), Answer(200, "{}")])
    delays = []
    monkeypatch.setattr(project_module, "send", lambda *args, **kwargs: next(answers))
    monkeypatch.setattr(project_module.time, "sleep", delays.append)
    monkeypatch.setattr(project_module.time, "time", lambda: 1735689600)
    project = FoundryProject("https://example.test/project", credential=lambda: "test-token")

    assert project.request("GET", "/run") == {}
    assert delays == [delay]


def test_get_retries_stop_after_five_answers(monkeypatch):
    sent, delays = [], []
    monkeypatch.setattr(
        project_module, "send", lambda *args, **kwargs: sent.append(args[0]) or Answer(503, "still unavailable")
    )
    monkeypatch.setattr(project_module.time, "sleep", delays.append)
    project = FoundryProject("https://example.test/project", credential=lambda: "test-token")

    with pytest.raises(FoundryRequestError, match="still unavailable"):
        project.request("GET", "/run")
    assert sent == ["GET"] * 5
    assert delays == [5, 10, 20, 40]


@pytest.mark.parametrize(("method", "status"), [("POST", 429), ("POST", 503), ("GET", 403), ("GET", 500)])
def test_effectful_posts_and_other_http_errors_are_not_retried(monkeypatch, method, status):
    sent = []
    monkeypatch.setattr(
        project_module, "send", lambda *args, **kwargs: sent.append(args[0]) or Answer(status, "refused")
    )
    project = FoundryProject("https://example.test/project", credential=lambda: "test-token")

    with pytest.raises(FoundryRequestError, match="refused"):
        project.request(method, "/run")
    assert sent == [method]


def test_retry_after_beyond_the_wait_limit_does_not_retry_early(monkeypatch):
    sent, delays = [], []
    monkeypatch.setattr(
        project_module,
        "send",
        lambda *args, **kwargs: sent.append(args[0]) or Answer(429, "busy", {"retry-after": "120"}),
    )
    monkeypatch.setattr(project_module.time, "sleep", delays.append)
    project = FoundryProject("https://example.test/project", credential=lambda: "test-token")

    with pytest.raises(FoundryRequestError, match="busy"):
        project.request("GET", "/run")
    assert sent == ["GET"]
    assert delays == []
