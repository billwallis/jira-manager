import dataclasses
import enum
import re
from typing import Self, TypedDict, NotRequired, Required

PROJECT_ID = "19684"  # Data Ecosystem & AI: Finance  (DEFIN)
TEAM_ID = "6933e7bd-dfcc-4128-85e3-1031949546a0"  # DEFIN_KIWI


def validate_jira_key(key: str) -> str:
    if re.match(pattern=r"^[A-Z]+-\d+$", string=key):
        return key

    raise ValueError(f"{key!r} is not a valid Jira key")


@dataclasses.dataclass
class LabelledID:
    id: str
    label: str


class LabelledEnum(enum.Enum):
    value: LabelledID

    def __str__(self):
        return self.label

    @classmethod
    def from_label(cls, label: str) -> Self:
        for issue_type in cls:
            if issue_type.label == label:
                return issue_type

        return cls(label)

    @property
    def id(self) -> str:
        return self.value.id

    @property
    def label(self) -> str:
        return self.value.label


class IssueType(LabelledEnum):
    EPIC = LabelledID(id="10000", label="Epic")
    STORY = LabelledID(id="10023", label="Story")
    TASK = LabelledID(id="10021", label="Task")
    BUG = LabelledID(id="10024", label="Bug")
    # SUBTASK = LabelledID(id="10022", label="Sub-task")
    SPIKE = LabelledID(id="10041", label="Spike")


class Priority(LabelledEnum):
    LOW = LabelledID(id="10010", label="Low")
    MEDIUM = LabelledID(id="10009", label="Medium")
    HIGH = LabelledID(id="10008", label="High")
    VERY_HIGH = LabelledID(id="10016", label="Very High")


class Label(enum.StrEnum):
    MANAGEMENT = "KiwiManagement"
    MODELLING = "KiwiDataModelling"
    ENGINEERING = "KiwiEngineering"
    ORANGE = "OrangeKiwi"
    RED = "RedKiwi"


class IDValue(TypedDict):
    id: str


class KeyValue(TypedDict):
    key: str


class MarshalledPayloadDescriptionContentItem(TypedDict):
    text: str
    type: str


class MarshalledPayloadDescriptionContent(TypedDict):
    content: MarshalledPayloadDescriptionContentItem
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
    issue_type: IssueType = dataclasses.field(default=IssueType.TASK)
    labels: list[Label] | None = dataclasses.field(default=None)
    parent: None = dataclasses.field(default=None)
    priority: Priority | None = dataclasses.field(default=None)
    project: str = dataclasses.field(default=PROJECT_ID)
    team: str = dataclasses.field(default=TEAM_ID)

    # TODO: I think this should live in the client, not here :thinking:
    def to_payload(self) -> MarshalledPayload:
        assignee = {} if self.assignee is None else {
            "assignee": {"id": self.assignee},
        }
        description = {} if self.description is None else {
            "description": {
              "content": [
                {
                  "content": [
                    {
                      "text": self.description,
                      "type": "text"
                    }
                  ],
                  "type": "paragraph"
                }
              ],
              "type": "doc",
              "version": 1
            },
        }
        issue_type = {"issuetype": {"id": self.issue_type.id}}
        labels: dict[str, list[Label]] = {} if self.labels is None else {
            "labels": self.labels,
        }
        parent: dict[str, dict] = {} if self.parent is None else {
            # TODO: Enforce that `self.parent` is a key, not ID or name
            "parent": {"key": self.parent},
        }
        priority = {} if self.priority is None else {
            "priority": {"id": self.priority.id},
        }
        project = {"project": {"id": self.project}}
        summary = {"summary": self.summary}
        team = {"customfield_10001": self.team}

        return {
            "fields": (
                {}
                | assignee
                | description
                | issue_type
                | labels
                | parent
                | priority
                | project
                | summary
                | team
            )
        }
