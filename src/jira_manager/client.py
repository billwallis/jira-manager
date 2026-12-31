import http
import json
from typing import Any, TypeAlias

import requests
import requests.auth

from jira_manager import create

BASE_URL = "https://{domain}.atlassian.net/"
DEFAULT_TIMEOUT_SECONDS = 60
DEFAULT_PAGE_SIZE = 100
MAX_RETRIES = 5

SimpleDict: TypeAlias = dict[str, None | bool | int | str]


class JiraClient:
    """
    Bridge class for the Jira API.
    """

    domain: str
    base_url: str

    def __init__(self, domain: str, key: str, secret: str) -> None:
        self.domain = domain
        self.base_url = BASE_URL.format(domain=domain)
        self.auth = requests.auth.HTTPBasicAuth(username=key, password=secret)

    @property
    def request_headers(self) -> dict[str, str]:
        """
        Default request headers.
        """

        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def graphql(
        self,
        query: str,
        variables: SimpleDict | None = None,
    ) -> requests.Response:
        """
        https://developer.atlassian.com/platform/atlassian-graphql-api/graphql/#overview
        """

        endpoint = "gateway/api/graphql"
        return requests.post(
            url=self.base_url + endpoint,
            headers=self.request_headers,
            auth=self.auth,
            data=json.dumps(
                {
                    "query": query,
                    "variables": {} if variables is None else variables,
                },
            ),
            timeout=DEFAULT_TIMEOUT_SECONDS,
        )

    def search_jql(self, jql: str, fields: list[str]) -> list[Any]:
        """
        https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/#api-rest-api-3-search-jql-get
        """

        endpoint = "rest/api/3/search/jql"
        query: SimpleDict = {
            "jql": jql,
            "maxResults": DEFAULT_PAGE_SIZE,
            "fields": ",".join(fields),
            "expand": "renderedFields,names",
            "nextPageToken": None,
        }
        search_results: list[Any] = []
        is_last = False
        while not is_last:
            response = requests.get(
                url=self.base_url + endpoint,
                headers=self.request_headers,
                auth=self.auth,
                params=query,
                timeout=DEFAULT_TIMEOUT_SECONDS,
            )
            if response.status_code != http.HTTPStatus.OK:
                raise RuntimeError(response.text)

            try:
                response_json = response.json()
            except requests.JSONDecodeError:
                # TODO: Do more stuff here
                return search_results

            required_keys = ["issues", "isLast"]
            for key in required_keys:
                if key not in response_json:
                    raise ValueError(f"response missing required key '{key}'")

            search_results.extend(response_json["issues"])
            is_last = response_json["isLast"]
            query["nextPageToken"] = response_json.get("nextPageToken")

        return search_results

    def create_issue(self, payload: create.MarshalledPayload) -> Any:
        """
        https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/#api-rest-api-3-issue-post
        """

        endpoint = f"/rest/api/3/issue"
        response = requests.post(
            url=self.base_url + endpoint,
            data=json.dumps(payload),
            headers=self.request_headers,
            auth=self.auth,
            timeout=DEFAULT_TIMEOUT_SECONDS,
        )
        if response.status_code != http.HTTPStatus.CREATED:
            raise RuntimeError(response.text)
        else:
            return response.json()

    def get_issue(self, issue_id_or_key: str) -> Any:
        """
        https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/#api-rest-api-3-issue-issueidorkey-get
        """

        endpoint = f"/rest/api/3/issue/{issue_id_or_key}"
        response = requests.get(
            url=self.base_url + endpoint,
            headers=self.request_headers,
            auth=self.auth,
            timeout=DEFAULT_TIMEOUT_SECONDS,
        )
        if response.status_code != http.HTTPStatus.OK:
            raise RuntimeError(response.text)
        else:
            return response.json()

    def get_fields(self) -> Any:
        """
        https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-fields/#api-rest-api-3-field-get
        """

        endpoint = f"/rest/api/3/field"
        response = requests.get(
            url=self.base_url + endpoint,
            headers=self.request_headers,
            auth=self.auth,
            timeout=DEFAULT_TIMEOUT_SECONDS,
        )
        if response.status_code != http.HTTPStatus.OK:
            raise RuntimeError(response.text)
        else:
            return response.json()
