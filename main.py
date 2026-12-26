import hashlib
import json
from datetime import datetime, timezone

from fastapi import FastAPI, Request, HTTPException, Query, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from schemas import PostCreate, PostResponse

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

posts: list[dict] = [
	{
		"id": 1,
		"title": "First Post",
		"content": "A test post whith some description",
		"author": "Anurag",
		"date_posted": "June 5th, 2026"
	},
	{
		"id": 2,
		"title": "Another Post",
		"content": "A slightly different post from large body of ponds",
		"author": "Amit",
		"date_posted": "June 15th, 2026"
	}

]


def _matches_if_none_match(header: str | None, etag: str) -> bool:
    """Apply the weak comparison required for GET If-None-Match validators."""
    if not header:
        return False

    for candidate in header.split(","):
        candidate = candidate.strip()
        if candidate == "*":
            return True
        if candidate.startswith("W/"):
            candidate = candidate[2:].strip()
        if candidate == etag:
            return True

    return False


@app.get("/posts", include_in_schema=False)
@app.get("/", include_in_schema=False)
def home(request: Request):
    return templates.TemplateResponse(request, "home.html", {"posts": posts, "title": "Home"})


@app.get("/posts/{post_id}", include_in_schema=False)
def post_page(request: Request, post_id: int):
	for post in posts:
		if post.get('id') == post_id:
			title = post['title'][:50]
			return templates.TemplateResponse(request, "post.html", {"post":post, "title": title})
	raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")


@app.get("/api/posts", response_model=list[PostResponse])
def get_posts(
    request: Request,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    author: str | None = Query(default=None, min_length=1, max_length=50),
):
    """Return a bounded page of posts with a revalidatable representation."""
    matching_posts = posts
    if author is not None:
        normalized_author = author.casefold()
        matching_posts = [
            post for post in posts
            if post["author"].casefold() == normalized_author
        ]

    page = matching_posts[offset : offset + limit]
    representation = json.dumps(
        page, ensure_ascii=False, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")
    etag = f'"{hashlib.sha256(representation).hexdigest()}"'
    headers = {"ETag": etag, "Cache-Control": "no-cache"}

    if _matches_if_none_match(request.headers.get("if-none-match"), etag):
        return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers=headers)

    return JSONResponse(content=page, headers=headers)


@app.post(
    "/api/posts",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_post(post: PostCreate):
    new_id = max(p["id"] for p in posts) + 1 if posts else 1
    new_post = {
        "id": new_id,
        "author": post.author,
        "title": post.title,
        "content": post.content,
        "date_posted": datetime.now(timezone.utc).date().isoformat(),
    }
    posts.append(new_post)
    return new_post


@app.get("/api/posts/{post_id}", response_model=PostResponse)
def get_post(post_id: int):
    for post in posts:
        if post.get("id") == post_id:
            return post
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")



@app.exception_handler(StarletteHTTPException)
def general_http_exception_handler(request: Request, exception: StarletteHTTPException):
    message = (
        exception.detail
        if exception.detail
        else "An error occurred. Please check your request and try again."
    )

    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=exception.status_code,
            content={"detail": message},
        )

    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": exception.status_code,
            "title": exception.status_code,
            "message": message,
        },
        status_code=exception.status_code,
    )


@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exception: RequestValidationError):
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exception.errors()},
        )

    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "title": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "message": "Invalid request. Please check your input and try again.",
        },
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )
