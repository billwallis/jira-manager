import enum
import functools
import pathlib
import dataclasses
import tomllib
from typing import Any, Literal, Self, TypeAlias

# TODO: Dynamic construction from the class annotations?

Data: TypeAlias = dict[str, Any]


@dataclasses.dataclass
class StrEnumConfig:
    enum_type: Literal["StrEnum"]
    enum_data: dict[str, str]

    @classmethod
    def from_dict(cls, data: Data) -> Self:
        return cls(
            enum_type=data["enum_type"],
            enum_data=data["enum_data"],
        )


@dataclasses.dataclass
class LabelledID:
    id: str
    label: str


class LabelledEnum(enum.Enum):
    value: LabelledID

    def __str__(self) -> str:
        return self.label

    @classmethod
    def from_label(cls, label: str) -> Self:
        for issue_type in cls:
            if issue_type.label == label:
                return issue_type

        # noinspection bad-return
        return cls(label)

    @property
    def id(self) -> str:
        return self.value.id

    @property
    def label(self) -> str:
        return self.value.label


@dataclasses.dataclass
class LabelledEnumConfig:
    enum_type: Literal["LabelledEnum"]
    enum_data: dict[str, LabelledID]

    @classmethod
    def from_dict(cls, data: Data) -> Self:
        return cls(
            enum_type=data["enum_type"],
            enum_data={
                k: LabelledID(**v) for k, v in data["enum_data"].items()
            },
        )


@dataclasses.dataclass
class IssueConfig:
    issue_types: LabelledEnumConfig
    priority: LabelledEnumConfig
    label: StrEnumConfig

    @classmethod
    def from_dict(cls, data: Data) -> Self:
        return cls(
            issue_types=LabelledEnumConfig.from_dict(data=data["issue_types"]),
            priority=LabelledEnumConfig.from_dict(data=data["priority"]),
            label=StrEnumConfig.from_dict(data=data["label"]),
        )


@dataclasses.dataclass
class Config:
    project_id: str
    team_id: str
    issue: IssueConfig

    @classmethod
    def from_dict(cls, data: Data) -> Self:
        return cls(
            project_id=data["project_id"],
            team_id=data["team_id"],
            issue=IssueConfig.from_dict(data=data["issue"]),
        )


@functools.cache
def read_config(config: pathlib.Path) -> Config:
    with open(config, "r+b") as f:
        content = tomllib.load(f)
        return Config.from_dict(content)
