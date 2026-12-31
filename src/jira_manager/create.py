import dataclasses
import enum
import pathlib
import re
from typing import TypedDict, NotRequired, Required

from jira_manager.config import (
    LabelledEnum,
    read_config,
)

HERE = pathlib.Path(__file__).parent
DEFAULT_CONFIG = read_config(HERE / "config.toml")
PROJECT_ID = DEFAULT_CONFIG.project_id
TEAM_ID = DEFAULT_CONFIG.team_id


def validate_jira_key(key: str) -> str:
    if re.match(pattern=r"^[A-Z]+-\d+$", string=key):
        return key

    raise ValueError(f"{key!r} is not a valid Jira key")


IssueType: type[LabelledEnum] = LabelledEnum(  # type: ignore
    "IssueType",
    DEFAULT_CONFIG.issue.issue_types.enum_data,
)

Priority: type[LabelledEnum] = LabelledEnum(  # type: ignore
    "Priority",
    DEFAULT_CONFIG.issue.priority.enum_data,
)

Label = enum.StrEnum(  # type: ignore
    "Label",
    DEFAULT_CONFIG.issue.label.enum_data,
)


class IDValue(TypedDict):
    id: str


class KeyValue(TypedDict):
    key: str


class MarshalledPayloadDescriptionContentItem(TypedDict):
    text: str
    type: str


class MarshalledPayloadDescriptionContent(TypedDict):
    content: list[MarshalledPayloadDescriptionContentItem]
    type: str


class MarshalledPayloadDescription(TypedDict):
    content: list[MarshalledPayloadDescriptionContent]
    type: str
    version: int


class MarshalledPayloadFields(TypedDict):
    assignee: NotRequired[IDValue]
    description: NotRequired[MarshalledPayloadDescription]
    issuetype: NotRequired[IDValue]
    labels: NotRequired[list[str]]
    parent: NotRequired[KeyValue]
    priority: NotRequired[IDValue]
    project: Required[IDValue]
    summary: Required[str]
    customfield_10001: Required[str]  # team


class MarshalledPayload(TypedDict):
    fields: MarshalledPayloadFields


@dataclasses.dataclass
class CreatePayload:
    summary: str

    assignee: str | None = dataclasses.field(default=None)
    description: str | None = dataclasses.field(default=None)
    issue_type: IssueType = dataclasses.field(default=IssueType.from_label("Task"))  # type: ignore
    labels: list[Label] | None = dataclasses.field(default=None)
    parent: str | None = dataclasses.field(default=None)
    priority: Priority | None = dataclasses.field(default=None)  # type: ignore
    project: str = dataclasses.field(default=PROJECT_ID)
    team: str = dataclasses.field(default=TEAM_ID)

    def __post_init__(self) -> None:
        if self.parent is not None:
            validate_jira_key(self.parent)

    # TODO: I think this should live in the client, not here :thinking:
    def to_payload(self) -> MarshalledPayload:
        payload = MarshalledPayload(
            fields={
                "summary": self.summary,
                "project": {"id": self.project},
                "customfield_10001": self.team,
                # "issuetype": {"id": self.issue_type.id},  # mypy doesn't like this :thinking:
                "issuetype": {"id": getattr(self.issue_type, "id")},
            },
        )

        if self.description is not None:
            payload["fields"]["description"] = MarshalledPayloadDescription(
                content=[
                    MarshalledPayloadDescriptionContent(
                        content=[
                            MarshalledPayloadDescriptionContentItem(
                                text=self.description,
                                type="text",
                            ),
                        ],
                        type="paragraph",
                    ),
                ],
                type="doc",
                version=1,
            )

        if self.assignee is not None:
            payload["fields"]["assignee"] = IDValue(id=self.assignee)
        if self.labels is not None:
            payload["fields"]["labels"] = [str(l) for l in self.labels]
        if self.parent is not None:
            payload["fields"]["parent"] = KeyValue(key=self.parent)
        if self.priority is not None:
            payload["fields"]["priority"] = IDValue(id=self.priority.id)

        return payload
