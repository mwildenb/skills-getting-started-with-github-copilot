from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src import app as app_module


@pytest.fixture
def client():
    with TestClient(app_module.app) as test_client:
        yield test_client


@pytest.fixture
def activity_data(monkeypatch):
    data = deepcopy(app_module.activities)
    monkeypatch.setattr(app_module, "activities", data)
    return data


def test_root_redirects_to_static_index(client):
    # Arrange
    path = "/"

    # Act
    response = client.get(path, follow_redirects=False)

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_available_activities(client, activity_data):
    # Arrange
    path = "/activities"

    # Act
    response = client.get(path)

    # Assert
    assert response.status_code == 200
    assert response.json() == activity_data


def test_signup_adds_participant_to_activity(client, activity_data):
    # Arrange
    activity_name = "Chess Club"
    email = "new-member@mergington.edu"

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Signed up {email} for {activity_name}"
    }
    assert activity_data[activity_name]["participants"][-1] == email


def test_signup_returns_not_found_for_unknown_activity(client, activity_data):
    # Arrange
    activity_name = "Unknown Club"

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": "student@mergington.edu"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}


def test_unregister_preserves_other_participants_and_allows_signup_again(
    client, activity_data
):
    # Arrange
    activity_name = "Chess Club"
    email = activity_data[activity_name]["participants"][0]
    other_participants = activity_data[activity_name]["participants"][1:]

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )
    remaining_participants = client.get("/activities").json()[activity_name][
        "participants"
    ]
    signup_response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {email} from {activity_name}"
    }
    assert remaining_participants == other_participants
    assert signup_response.status_code == 200


def test_unregister_returns_not_found_for_unknown_activity(client, activity_data):
    # Arrange
    activity_name = "Unknown"
    email = "student@example.com"

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregistering_missing_participant_does_not_change_activity(
    client, activity_data
):
    # Arrange
    activity_name = "Chess Club"
    email = "unknown@example.com"
    original_participants = activity_data[activity_name]["participants"].copy()

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"
    assert activity_data[activity_name]["participants"] == original_participants
