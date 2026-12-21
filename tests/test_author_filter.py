import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture
def client():
    original_posts = main.posts[:]
    main.posts[:] = [
        {
            "id": 1,
            "title": "First",
            "content": "First post",
            "author": "Anurag",
            "date_posted": "2026-12-01",
        },
        {
            "id": 2,
            "title": "Second",
            "content": "Second post",
            "author": "Amit",
            "date_posted": "2026-12-02",
        },
        {
            "id": 3,
            "title": "Third",
            "content": "Third post",
            "author": "Anurag",
            "date_posted": "2026-12-03",
        },
    ]
    with TestClient(main.app) as test_client:
        yield test_client
    main.posts[:] = original_posts


def test_author_filter_is_case_insensitive(client):
    response = client.get("/api/posts", params={"author": "ANURAG"})

    assert response.status_code == 200
    assert [post["id"] for post in response.json()] == [1, 3]


def test_pagination_is_applied_after_author_filter(client):
    response = client.get(
        "/api/posts",
        params={"author": "Anurag", "offset": 1, "limit": 1},
    )

    assert response.status_code == 200
    assert [post["id"] for post in response.json()] == [3]


def test_unknown_author_returns_empty_list(client):
    response = client.get("/api/posts", params={"author": "Unknown"})

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("author", ["", "x" * 51])
def test_invalid_author_length_is_rejected(client, author):
    response = client.get("/api/posts", params={"author": author})

    assert response.status_code == 422
