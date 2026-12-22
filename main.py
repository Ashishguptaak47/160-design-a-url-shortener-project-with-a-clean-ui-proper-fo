from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import URLRepository
from app.schemas import ShortenRequest, ShortenResponse, StatsResponse
from app.utils import generate_code, generate_qr_svg, sanitize_code, validate_url

app = FastAPI(
    title="SwiftRoute URL Shortener",
    description="High-performance, clean URL shortener with real-time analytics and QR code generation.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")
repo = URLRepository()


def get_base_url(request: Request) -> str:
    return str(request.base_url).rstrip("/")


# --- Web UI Routes ---
@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    urls = repo.list_all()
    base_url = get_base_url(request)
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "urls": urls, "base_url": base_url},
    )


@app.get("/stats/{code}", response_class=HTMLResponse)
async def stats_view(code: str, request: Request):
    clean = sanitize_code(code)
    url_record = repo.get_by_code(clean)
    if not url_record:
        raise HTTPException(status_code=404, detail="Short link not found")

    clicks = repo.get_clicks_for_url(clean)
    base_url = get_base_url(request)
    short_link = f"{base_url}/{clean}"
    qr_svg = generate_qr_svg(short_link)

    return templates.TemplateResponse(
        "stats.html",
        {
            "request": request,
            "url": url_record,
            "clicks": clicks,
            "base_url": base_url,
            "qr_svg": qr_svg,
        },
    )


# --- API Endpoints ---
@app.post("/api/shorten", response_model=ShortenResponse, status_code=status.HTTP_201_CREATED)
async def create_short_url(payload: ShortenRequest, request: Request):
    raw_url = str(payload.url).strip()
    if not validate_url(raw_url):
        raise HTTPException(status_code=400, detail="Invalid URL format")

    if payload.custom_code:
        code = sanitize_code(payload.custom_code)
        if len(code) < 3:
            raise HTTPException(status_code=400, detail="Alias must have at least 3 alphanumeric characters")
        existing = repo.get_by_code(code)
        if existing:
            raise HTTPException(status_code=409, detail="Custom code is already in use")
    else:
        # Generate a unique code
        for _ in range(5):
            code = generate_code(6)
            if not repo.get_by_code(code):
                break
        else:
            code = generate_code(8)

    record = repo.create_url(code=code, original_url=raw_url)
    if not record:
        raise HTTPException(status_code=409, detail="Could not create short URL code")

    base_url = get_base_url(request)
    return ShortenResponse(
        code=record["code"],
        short_url=f"{base_url}/{record['code']}",
        original_url=record["original_url"],
        clicks=record["clicks"],
        created_at=str(record["created_at"]),
        qr_code_url=f"{base_url}/api/links/{record['code']}/qr",
    )


@app.get("/api/links", response_model=list[dict])
async def list_links():
    return repo.list_all()


@app.get("/api/links/{code}", response_model=StatsResponse)
async def link_stats(code: str):
    clean = sanitize_code(code)
    url_record = repo.get_by_code(clean)
    if not url_record:
        raise HTTPException(status_code=404, detail="Short link not found")

    clicks = repo.get_clicks_for_url(clean)
    return StatsResponse(
        code=url_record["code"],
        original_url=url_record["original_url"],
        clicks=url_record["clicks"],
        created_at=str(url_record["created_at"]),
        last_accessed=str(url_record["last_accessed"]) if url_record["last_accessed"] else None,
        recent_clicks=[
            {
                "id": c["id"],
                "clicked_at": str(c["clicked_at"]),
                "referrer": c["referrer"],
                "user_agent": c["user_agent"],
            }
            for c in clicks
        ],
    )


@app.get("/api/links/{code}/qr")
async def get_qr_svg(code: str, request: Request):
    clean = sanitize_code(code)
    url_record = repo.get_by_code(clean)
    if not url_record:
        raise HTTPException(status_code=404, detail="Short link not found")

    target_link = f"{get_base_url(request)}/{clean}"
    svg_data = generate_qr_svg(target_link)
    return Response(content=svg_data, media_type="image/svg+xml")


@app.delete("/api/links/{code}")
async def delete_link(code: str):
    clean = sanitize_code(code)
    deleted = repo.delete_by_code(clean)
    if not deleted:
        raise HTTPException(status_code=404, detail="Short link not found")
    return {"status": "success", "message": f"Short link '{clean}' deleted"}


# --- Redirection Endpoint ---
@app.get("/{code}")
async def redirect_short_url(code: str, request: Request):
    clean = sanitize_code(code)
    # Prevent conflict with static or docs
    if clean in ("docs", "openapi.json", "favicon.ico", "static"):
        raise HTTPException(status_code=404, detail="Not found")

    ref = request.headers.get("referer")
    ua = request.headers.get("user-agent")
    target_url = repo.record_click(code=clean, referrer=ref, user_agent=ua)
    if not target_url:
        raise HTTPException(status_code=404, detail="Short URL not found")

    return RedirectResponse(url=target_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
