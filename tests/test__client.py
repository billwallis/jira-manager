import http
import types
from typing import Any, NoReturn

import pytest
import requests

from jira_manager import client, create


@pytest.fixture
def jira_client() -> client.JiraClient:
    return client.JiraClient(
        domain="foo-bar",
        key="foo",
        secret="B4r!",
    )


def test__client__can_be_instantiated(jira_client: client.JiraClient):
    assert jira_client.domain == "foo-bar"
    assert jira_client.base_url == "https://foo-bar.atlassian.net/"
    assert jira_client.request_headers == {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def test__client__can_post_graphql_query(
    jira_client: client.JiraClient,
    monkeypatch: pytest.MonkeyPatch,
):
    query = "query getMe {me {user {... on AtlassianAccountUser {accountId}}}}"

    def mock_post(**kwargs: Any):
        assert kwargs["url"] == "https://foo-bar.atlassian.net/gateway/api/graphql"
        assert kwargs["data"] == f'{{"query": "{query}", "variables": {{}}}}'

    monkeypatch.setattr(requests, "post", mock_post)
    jira_client.graphql(query=query)


def test__client__can_search_jql(
    jira_client: client.JiraClient,
    monkeypatch: pytest.MonkeyPatch,
):
    jql = "project = X order by updated -30d"
    fields = ["key", "foo", "bar"]

    def mock_get(**kwargs: Any):
        assert kwargs["url"] == "https://foo-bar.atlassian.net/rest/api/3/search/jql"
        assert kwargs["params"] == {
            "jql": jql,
            "maxResults": 100,
            "fields": "key,foo,bar",
            "expand": "renderedFields,names",
            "nextPageToken": None,
        }

        return types.SimpleNamespace(
            status_code=http.HTTPStatus.OK,
            json=lambda: {"issues": [], "isLast": True},
        )

    monkeypatch.setattr(requests, "get", mock_get)
    jira_client.search_jql(jql=jql, fields=fields)


def test__client__can_search_jql_with_multiple_results(
    jira_client: client.JiraClient,
    monkeypatch: pytest.MonkeyPatch,
):
    search_results = {
        None: types.SimpleNamespace(
            status_code=http.HTTPStatus.OK,
            json=lambda: {
                "issues": ["X-1", "X-2", "X-3"],
                "isLast": False,
                "nextPageToken": "Cx-page1",
            },
        ),
        "Cx-page1": types.SimpleNamespace(
            status_code=http.HTTPStatus.OK,
            json=lambda: {
                "issues": ["X-4", "X-5", "X-6"],
                "isLast": False,
                "nextPageToken": "Cx-page2",
            },
        ),
        "Cx-page2": types.SimpleNamespace(
            status_code=http.HTTPStatus.OK,
            json=lambda: {
                "issues": ["X-7", "X-8"],
                "isLast": True,
            },
        ),
    }

    def mock_get(**kwargs: Any):
        return search_results[kwargs["params"].get("nextPageToken")]

    monkeypatch.setattr(requests, "get", mock_get)
    results = jira_client.search_jql(jql="project = X", fields=[])
    assert results == ["X-1", "X-2", "X-3", "X-4", "X-5", "X-6", "X-7", "X-8"]


def test__client__search_jql_raises_runtime_error_without_200(
    jira_client: client.JiraClient,
    monkeypatch: pytest.MonkeyPatch,
):
    def mock_get(**kwargs: Any):
        return types.SimpleNamespace(
            status_code=http.HTTPStatus.BAD_REQUEST,
            text="oh no!",
        )

    monkeypatch.setattr(requests, "get", mock_get)
    with pytest.raises(RuntimeError):
        jira_client.search_jql(jql="project = X", fields=[])


def test__client__search_jql_json_error_exits_early(
    jira_client: client.JiraClient,
    monkeypatch: pytest.MonkeyPatch,
):
    def raise_json_decode_error() -> NoReturn:
        raise requests.JSONDecodeError("", "", 0)

    def mock_get(**kwargs: Any):
        return types.SimpleNamespace(
            status_code=http.HTTPStatus.OK,
            json=lambda: raise_json_decode_error(),
        )

    monkeypatch.setattr(requests, "get", mock_get)
    results = jira_client.search_jql(jql="project = X", fields=[])
    assert results == []


def test__client__search_jql_missing_keys_raises_value_error(
    jira_client: client.JiraClient,
    monkeypatch: pytest.MonkeyPatch,
):
    def mock_get(**kwargs: Any):
        return types.SimpleNamespace(
            status_code=http.HTTPStatus.OK,
            # no `isLast` flag
            json=lambda: {"issues": ["X-1", "X-2", "X-3"]},
        )

    monkeypatch.setattr(requests, "get", mock_get)
    with pytest.raises(ValueError):
        jira_client.search_jql(jql="project = X", fields=[])


def test__client__can_create_issue(
    jira_client: client.JiraClient,
    monkeypatch: pytest.MonkeyPatch,
):
    issue = {
        "id": "12345",
        "self": "https://domain.atlassian.net/rest/api/3/issue/12345",
        "key": "ABC-123",
        "fields": {
            "summary": "Something awesome",
            "project": {
              "self": "https://domain.atlassian.net/rest/api/3/project/1729",
              "id": "1729",
              "key": "AWE",
              "name": "Project Awesome",
            },
        },
    }
    def mock_post(**kwargs: Any):
        return types.SimpleNamespace(
            status_code=http.HTTPStatus.CREATED,
            json=lambda: issue,
        )

    payload = create.MarshalledPayload(
        fields={
            "project": {"id": "1729"},
            "summary": "Something awesome",
            "customfield_10001": "12ab-cd34",
        },
    )
    monkeypatch.setattr(requests, "post", mock_post)
    assert jira_client.create_issue(payload) == issue


def test__client__create_issue_raises_error(
    jira_client: client.JiraClient,
    monkeypatch: pytest.MonkeyPatch,
):
    def mock_post(**kwargs: Any):
        return types.SimpleNamespace(
            status_code=http.HTTPStatus.BAD_REQUEST,
            text="Bad request",
        )

    monkeypatch.setattr(requests, "post", mock_post)
    with pytest.raises(RuntimeError):
        jira_client.create_issue({"foo": "bar"})  # type: ignore


def test__client__can_get_issue_by_key(
    jira_client: client.JiraClient,
    monkeypatch: pytest.MonkeyPatch,
):
    issue = {
        "id": "12345",
        "self": "https://domain.atlassian.net/rest/api/3/issue/12345",
        "key": "ABC-123",
        "fields": {},
    }
    def mock_get(**kwargs: Any):
        return types.SimpleNamespace(
            status_code=http.HTTPStatus.OK,
            json=lambda: issue,
        )

    monkeypatch.setattr(requests, "get", mock_get)
    assert jira_client.get_issue(issue_id_or_key="ABC-123") == issue


def test__client__get_issue_raises_error(
    jira_client: client.JiraClient,
    monkeypatch: pytest.MonkeyPatch,
):
    def mock_get(**kwargs: Any):
        return types.SimpleNamespace(
            status_code=http.HTTPStatus.NOT_FOUND,
            text="Issue not found",
        )

    monkeypatch.setattr(requests, "get", mock_get)
    with pytest.raises(RuntimeError):
        jira_client.get_issue(issue_id_or_key="ABC-123")


def test__client__can_get_fields(
    jira_client: client.JiraClient,
    monkeypatch: pytest.MonkeyPatch,
):
    fields = [
        {"id": "issuekey", "key": "issuekey", "name": "Key"},
        {"id": "summary", "key": "summary", "name": "Summary"},
        {"id": "customfield_10001", "key": "customfield_10001", "name": "Team"},
    ]
    def mock_get(**kwargs: Any):
        return types.SimpleNamespace(
            status_code=http.HTTPStatus.OK,
            json=lambda: fields,
        )

    monkeypatch.setattr(requests, "get", mock_get)
    assert jira_client.get_fields() == fields


def test__client__get_fields_raises_error(
    jira_client: client.JiraClient,
    monkeypatch: pytest.MonkeyPatch,
):
    def mock_get(**kwargs: Any):
        return types.SimpleNamespace(
            status_code=http.HTTPStatus.BAD_GATEWAY,
            text="You shall not pass!",
        )

    monkeypatch.setattr(requests, "get", mock_get)
    with pytest.raises(RuntimeError):
        jira_client.get_fields()
