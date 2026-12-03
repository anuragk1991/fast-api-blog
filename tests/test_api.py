from datetime import date

import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture()
def client():
    original_posts = [post.copy() for post in main.posts]
    main.posts[:] = [post.copy() for post in original_posts]
    with TestClient(main.app) as test_client:
        yield test_client
    main.posts[:] = original_posts


def test_list_posts_returns_seeded_posts(client):
    response = client.get("/api/posts")

    assert response.status_code == 200
    assert [post["id"] for post in response.json()] == [1, 2]


def test_create_post_assigns_next_id_and_current_date(client):
    response = client.post(
        "/api/posts",
        json={
            "title": "A new post",
            "content": "Created through the API",
            "author": "Portfolio",
        },
    )

    assert response.status_code == 201
    created = response.json()
    assert created["id"] == 3
    assert created["date_posted"] == date.today().isoformat()


def test_get_post_returns_matching_post(client):
    response = client.get("/api/posts/1")

    assert response.status_code == 200
    assert response.json()["title"] == "First Post"


def test_get_missing_post_returns_404(client):
    response = client.get("/api/posts/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Post not found"}


def test_create_post_rejects_empty_title(client):
    response = client.post(
        "/api/posts",
        json={"title": "", "content": "Content", "author": "Portfolio"},
    )

    assert response.status_code == 422
