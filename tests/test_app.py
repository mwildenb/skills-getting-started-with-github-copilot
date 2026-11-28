import unittest
from copy import deepcopy

from fastapi.testclient import TestClient

from src.app import activities, app


class UnregisterTests(unittest.TestCase):
    def setUp(self):
        original = deepcopy(activities)
        self.addCleanup(self.restore_activities, original)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def restore_activities(self, original):
        activities.clear()
        activities.update(original)

    def test_unregister_preserves_other_participants_and_allows_signup_again(self):
        email = activities["Chess Club"]["participants"][0]
        others = activities["Chess Club"]["participants"][1:]
        response = self.client.delete(
            "/activities/Chess%20Club/signup", params={"email": email}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"message": f"Unregistered {email} from Chess Club"}
        )
        self.assertEqual(
            self.client.get("/activities").json()["Chess Club"]["participants"], others
        )
        self.assertEqual(
            self.client.post(
                "/activities/Chess%20Club/signup", params={"email": email}
            ).status_code,
            200,
        )

    def test_unknown_activity(self):
        response = self.client.delete(
            "/activities/Unknown/signup", params={"email": "student@example.com"}
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Activity not found")

    def test_missing_registration_does_not_change_participants(self):
        original = deepcopy(activities)
        response = self.client.delete(
            "/activities/Chess%20Club/signup", params={"email": "unknown@example.com"}
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json()["detail"], "Student is not signed up for this activity"
        )
        self.assertEqual(activities, original)


if __name__ == "__main__":
    unittest.main()
