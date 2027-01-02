from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import sys
from collections.abc import Sequence
from typing import assert_never

from jira_manager import create
from jira_manager.client import JiraClient


def _get_version() -> str:
    return f"%(prog)s {importlib.metadata.version('jira-manager')}"


def _get(args: argparse.Namespace) -> int:
    if args.domain == "issue":
        jc = JiraClient(
            domain=os.environ["JIRA_DOMAIN"],
            key=os.environ["JIRA_KEY"],
            secret=os.environ["JIRA_SECRET"],
        )
        print(json.dumps(jc.get_issue(args.issue_id_or_key)))
        return 0

    raise assert_never(args.domain)  # pragma: no cover  (this is handled by argparse)


def _create(args: argparse.Namespace) -> int:
    if args.domain == "issue":
        jc = JiraClient(
            domain=os.environ["JIRA_DOMAIN"],
            key=os.environ["JIRA_KEY"],
            secret=os.environ["JIRA_SECRET"],
        )
        # TODO: Get the properties interactively, like the copier `copy` command
        create_keys = [
            "summary",
            "description",
            "assignee",
            "parent",
            "issue_type",
            "priority",
            "labels",
        ]
        create_args = {k: getattr(args, k) for k in create_keys if getattr(args, k)}
        create_payload = create.CreatePayload(**create_args)
        if args.debug:
            print(create_payload)
            return 0
        try:
            response = jc.create_issue(payload=create_payload.to_payload())
            key = response["key"]
            url = jc.base_url + f"browse/{key}"
            print(json.dumps({"key": key, "url": url}))
            return 0
        except RuntimeError as err:
            print(f"error: {err}", file=sys.stderr)
            return 1

    raise assert_never(args.domain)  # pragma: no cover  (this is handled by argparse)


def main(argv: Sequence[str] | None = None) -> int:
    """
    Parse the arguments and run the command.
    """

    parser = argparse.ArgumentParser(prog="jira-manager")
    parser.add_argument(
        *("-v", "--version"),
        action="version",
        version=_get_version(),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("help")

    parser__get = subparsers.add_parser("get")
    get__subparsers = parser__get.add_subparsers(
        dest="domain",
        required=True,
    )
    get__subparsers__issue = get__subparsers.add_parser("issue")
    get__subparsers__issue.add_argument("issue_id_or_key")

    parser__create = subparsers.add_parser("create")
    create__subparsers = parser__create.add_subparsers(
        dest="domain",
        required=True,
    )
    create_issue_parser = create__subparsers.add_parser("issue")
    create_issue_parser.add_argument("--summary", required=True)
    create_issue_parser.add_argument("--description")
    create_issue_parser.add_argument("--assignee")
    create_issue_parser.add_argument(
        "--parent",
        type=create.validate_jira_key,
    )
    create_issue_parser.add_argument(
        "--issue-type",
        type=create.IssueType.from_label,
        choices=list(create.IssueType),
    )
    create_issue_parser.add_argument(
        "--priority",
        type=create.Priority.from_label,
        choices=list(create.Priority),
    )
    create_issue_parser.add_argument(
        "--labels",
        type=create.Label,
        choices=list(create.Label),
        nargs="*",
    )
    create_issue_parser.add_argument(
        "--debug",
        action=argparse.BooleanOptionalAction,
    )

    args = parser.parse_args(argv)
    match args.command:
        case "help":
            parser.print_help()
            return 0
        case "get":
            return _get(args)
        case "create":
            return _create(args)
        case _ as unreachable:
            assert_never(unreachable)  # pragma: no cover


if __name__ == "__main__":
    raise SystemExit(main())  # pragma: no cover
