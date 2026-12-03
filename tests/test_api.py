import copy
import unittest
from datetime import date

from fastapi.testclient import TestClient

import main


class BlogApiTests(unittest.TestCase):
    def setUp(self):
        self.original_posts = copy.deepcopy(main.posts)
        main.posts = copy.deepcopy(self.original_posts)
        self.client = TestClient(main.app)

    def tearDown(self):
        main.posts = self.original_posts

    def test_list_posts_returns_seed_data(self):
        response = self.client.get("/api/posts")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 2)
        self.assertEqual(response.json()[0]["title"], "First Post")

    def test_get_existing_post(self):
        response = self.client.get("/api/posts/1")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["author"], "Anurag")

    def test_get_missing_post_returns_404(self):
        response = self.client.get("/api/posts/999")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Post not found")

    def test_create_post_uses_current_date(self):
        response = self.client.post(
            "/api/posts",
            json={
                "title": "A new post",
                "content": "A useful test post",
                "author": "Test Author",
            },
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["id"], 3)
        self.assertEqual(
            response.json()["date_posted"],
            date.today().strftime("%B %d, %Y").replace(" 0", " "),
        )

    def test_invalid_post_payload_returns_422(self):
        response = self.client.post(
            "/api/posts",
            json={"title": "", "content": "Missing a valid title", "author": "Tester"},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
