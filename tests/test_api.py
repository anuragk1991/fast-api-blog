from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture()
def client():
    original_posts = [post.copy() for post in main.posts]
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
    assert created["date_posted"] == datetime.now(timezone.utc).date().isoformat()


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


def test_list_posts_supports_limit_and_offset(client):
    response = client.get("/api/posts", params={"offset": 1, "limit": 1})

    assert response.status_code == 200
    assert [post["id"] for post in response.json()] == [2]


def test_list_posts_returns_empty_page_past_end(client):
    response = client.get("/api/posts", params={"offset": 20})

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    "params",
    [{"offset": -1}, {"limit": 0}, {"limit": 101}],
)
def test_list_posts_rejects_invalid_pagination(client, params):
    response = client.get("/api/posts", params=params)

    assert response.status_code == 422


def test_list_posts_returns_etag_and_revalidates_matching_request(client):
    initial = client.get("/api/posts")

    assert initial.status_code == 200
    etag = initial.headers["etag"]
    assert initial.headers["cache-control"] == "no-cache"

    revalidated = client.get("/api/posts", headers={"If-None-Match": etag})

    assert revalidated.status_code == 304
    assert revalidated.content == b""
    assert revalidated.headers["etag"] == etag


def test_list_posts_accepts_weak_if_none_match_validator(client):
    initial = client.get("/api/posts")
    weak_etag = f'W/{initial.headers["etag"]}'

    response = client.get("/api/posts", headers={"If-None-Match": weak_etag})

    assert response.status_code == 304


def test_list_posts_accepts_wildcard_if_none_match(client):
    response = client.get("/api/posts", headers={"If-None-Match": "*"})

    assert response.status_code == 304


def test_list_posts_etag_changes_when_representation_changes(client):
    initial = client.get("/api/posts")

    created = client.post(
        "/api/posts",
        json={
            "title": "A new post",
            "content": "Changes the collection representation",
            "author": "Portfolio",
        },
    )

    updated = client.get("/api/posts")

    assert created.status_code == 201
    assert updated.status_code == 200
    assert updated.headers["etag"] != initial.headers["etag"]
