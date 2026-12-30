import contextlib
import dataclasses
import os
import pathlib
import subprocess
import sys
import unittest.mock
from collections.abc import Generator, Sequence
from typing import Any

import pytest

from jira_manager import cli
import jira_manager.client

BASE_URL = "https://domain.atlassian.net/"


@contextlib.contextmanager
def env_vars() -> Generator[None]:
    with unittest.mock.patch.dict(
        os.environ,
        {
            "JIRA_DOMAIN": "domain",
            "JIRA_KEY": "foo@bar.com",
            "JIRA_SECRET": "shhh!",
        }
    ):
        yield


@dataclasses.dataclass
class MockResponse:
    key: str

    def __getitem__(self, item: str) -> Any:
        return getattr(self, item)


class MockJiraClient:
    def __init__(self, **kwargs) -> None:
        _ = kwargs  # just to keep static analysis happy
        self.base_url = BASE_URL

    @staticmethod
    def get_issue(issue_key_or_id: str) -> dict:
        responses = {
            "ABC-123": {
                "id": "12345",
                "self": "https://domain.atlassian.net/rest/api/3/issue/12345",
                "key": "ABC-123",
                "fields": {},
            },
        }
        return responses[issue_key_or_id]

    @staticmethod
    def create_issue(payload: dict) -> MockResponse:  # pragma: no cover
        p_summary = payload["fields"]["summary"]
        if p_summary == "error":
            raise RuntimeError("I'm a doctor, Jim, not a Jira ticket!")

        responses = {
            # summary: response
            "Test 1": MockResponse(key="ABC-123"),
            "Test 2": MockResponse(key="XYZ-1729"),
        }
        for summary, resp in responses.items():
            if summary == p_summary:
                return resp
        else:
            raise KeyError(f"'{p_summary}' not found")


@pytest.fixture(autouse=True)
def mock_jira_client(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(
        jira_manager.cli,
        "JiraClient",
        MockJiraClient,
    )


def test__cli__can_print_version():
    exe = str(pathlib.Path(sys.executable).parent / "jira-manager")
    proc = subprocess.run((exe, "--version"), capture_output=True)
    assert proc.returncode == 0
    assert proc.stdout == b"jira-manager 0.0.0\n"


def test__cli__no_args_prints_help(capsys: pytest.CaptureFixture):
    rc = cli.main([])
    captured = capsys.readouterr()
    exe = str(pathlib.Path(sys.executable).parent / "jira-manager")
    help_ = subprocess.run((exe, "--help"), capture_output=True)
    assert rc == 0
    assert captured.out == help_.stdout.decode("utf-8")


def test__help__prints_help(capsys: pytest.CaptureFixture):
    rc = cli.main(["help"])
    captured = capsys.readouterr()
    exe = str(pathlib.Path(sys.executable).parent / "jira-manager")
    help_ = subprocess.run((exe, "--help"), capture_output=True)
    assert rc == 0
    assert captured.out == help_.stdout.decode("utf-8")


def test__cli__can_get_issue(capsys: pytest.CaptureFixture):
    with env_vars():
        rc = cli.main(["get", "issue", "ABC-123"])

    captured = capsys.readouterr()
    assert rc == 0
    assert captured.out == '{"id": "12345", "self": "https://domain.atlassian.net/rest/api/3/issue/12345", "key": "ABC-123", "fields": {}}\n'
    assert captured.err == ""


@pytest.mark.parametrize(
    "args, expected",
    [
        (
            ["--summary", "Test 1"],
            '{"key": "ABC-123", "url": "https://domain.atlassian.net/browse/ABC-123"}\n',
        ),
        (
            [
                *("--summary", "Test 2"),
                *("--description", "Something something dark side"),
                *("--parent", "XYZ-1"),
                *("--issue-type", "Bug"),
                *("--priority", "Very High"),
                *("--labels", "KiwiEngineering", "OrangeKiwi", "RedKiwi"),
            ],
            '{"key": "XYZ-1729", "url": "https://domain.atlassian.net/browse/XYZ-1729"}\n',
        ),
    ],
)
def test__cli__create_issue__can_create_an_issue(
    capsys: pytest.CaptureFixture,
    args: Sequence[str],
    expected: str,
):
    with env_vars():
        rc = cli.main(["create", "issue", *args])

    captured = capsys.readouterr()
    assert rc == 0
    assert captured.out == expected
    assert captured.err == ""


def test__cli__create_issue__is_skipped_when_debugging_enabled(
    capsys: pytest.CaptureFixture,
):
    with env_vars():
        rc = cli.main(["create", "issue", "--summary", "Test 1", "--debug"])

    captured = capsys.readouterr()
    assert rc == 0
    assert captured.out == "CreatePayload(summary='Test 1', assignee=None, description=None, issue_type=<IssueType.TASK: LabelledID(id='10021', label='Task')>, labels=None, parent=None, priority=None, project='19684', team='6933e7bd-dfcc-4128-85e3-1031949546a0')\n"
    assert captured.err == ""


def test__cli__create_issue__returns_non_zero_exit_code_on_failure(
    capsys: pytest.CaptureFixture,
):
    with env_vars():
        rc = cli.main(["create", "issue", "--summary", "error"])

    captured = capsys.readouterr()
    assert rc == 1
    assert captured.out == ""
    assert captured.err == "error: I'm a doctor, Jim, not a Jira ticket!\n"
