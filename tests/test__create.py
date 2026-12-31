import pytest

from jira_manager import create, config


@pytest.mark.parametrize(
    "key",
    [
        "A-0",
        "ABC-123",
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ-1234567890",
    ],
)
def test__validate_jira_key__can_match_valid_key(key: str):
    assert key == create.validate_jira_key(key)


@pytest.mark.parametrize(
    "key",
    ["", "A", "0", "A0", "abc-123", "ABC_123"],
)
def test__validate_jira_key__raises_error_with_invalid_key(key: str):
    with pytest.raises(ValueError):
        create.validate_jira_key(key)


class CustomLabelledEnum(config.LabelledEnum):
    FOO = config.LabelledID(id="101", label="Foo")
    BAR = config.LabelledID(id="102", label="Bar")
    BAZ = config.LabelledID(id="103", label="Baz")


@pytest.mark.parametrize(
    "id_, label",
    [
        ("101", "Foo"),
        ("102", "Bar"),
        ("103", "Baz"),
    ],
)
def test__labelled_enum__can_be_instantiated_from_label(
    id_: str,
    label: str,
):
    labelled_enum = CustomLabelledEnum.from_label(label=label)
    assert labelled_enum.id == id_
    assert labelled_enum.label == label
    assert str(labelled_enum) == label


def test__labelled_enum__raises_error_on_unknown_label():
    with pytest.raises(ValueError):
        CustomLabelledEnum.from_label("Unknown")


def test__payload__can_be_minimally_instantiated():
    payload = create.CreatePayload(summary="Something")
    assert payload.summary == "Something"
    assert payload.assignee is None
    assert payload.description is None
    assert payload.issue_type == create.IssueType.from_label("Task")
    assert payload.labels is None
    assert payload.parent is None
    assert payload.priority is None
    assert payload.project == create.PROJECT_ID
    assert payload.team == create.TEAM_ID


@pytest.mark.parametrize(
    "payload, marshalled",
    [
        (
            create.CreatePayload(summary="Something"),
            create.MarshalledPayload(
                fields={
                    "summary": "Something",
                    "issuetype": {"id": create.IssueType.from_label("Task").id},
                    "project": {"id": create.PROJECT_ID},
                    "customfield_10001": create.TEAM_ID,
                },
            ),
        ),
        (
            create.CreatePayload(
                summary="Something else",
                project="12345",
                team="ab12-34cd",
                issue_type=create.IssueType.from_label("Story"),
                description="What a beaut!",
                assignee="1729",
                labels=[
                    create.Label("KiwiEngineering"),
                    create.Label("OrangeKiwi"),
                ],
                parent="FOO-999",
                priority=create.Priority.from_label("Very High"),
            ),
            create.MarshalledPayload(
                fields={
                    "summary": "Something else",
                    "project": {"id": "12345"},
                    "customfield_10001": "ab12-34cd",
                    "issuetype": {"id": create.IssueType.from_label("Story").id},
                    "description": {
                        "content": [
                            {
                                "content": [
                                    {
                                        "text": "What a beaut!",
                                        "type": "text",
                                    },
                                ],
                                "type": "paragraph",
                            },
                        ],
                        "type": "doc",
                        "version": 1,
                    },
                    "assignee": {"id": "1729"},
                    "labels": ["KiwiEngineering", "OrangeKiwi"],
                    "parent": {"key": "FOO-999"},
                    "priority": {"id": "10016"},
                },
            ),
        ),
    ],
)
def test__payload__can_be_converted_to_payload(
    payload: create.CreatePayload,
    marshalled: create.MarshalledPayload,
):
    assert payload.to_payload() == marshalled
