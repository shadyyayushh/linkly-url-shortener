from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl, field_validator
import secrets
import string

from app.database import get_db_connection

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from starlette.requests import Request

import os
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8001")


app = FastAPI(
    title="URL Shortener API",
    description="A URL shortening service built with FastAPI and PostgreSQL",
    version="2.0.0"
)
app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static"
)


limiter = Limiter(key_func=get_remote_address)

app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)


RESERVED_CODES = {
    "docs",
    "redoc",
    "health",
    "analytics",
    "openapi"
}



class URLRequest(BaseModel):
    url: HttpUrl
    custom_code: str | None = None

    @field_validator("url")
    @classmethod
    def validate_url_length(cls, value):
        if len(str(value)) > 2048:
            raise ValueError("URL cannot exceed 2048 characters")
        return value



def generate_short_code(length=6):
    characters = string.ascii_letters + string.digits
    return ''.join(secrets.choice(characters) for _ in range(length))


@app.get("/")
def home():
    return FileResponse("app/static/index.html")


@app.get("/health")
def health_check():
    return {"status": "healthy"}



@app.post("/shorten")
@limiter.limit("10/minute")
def shorten_url(request: Request, data: URLRequest):
    original_url = str(data.url)
    custom_code = data.custom_code

    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:

                if custom_code:
                    if custom_code.lower() in RESERVED_CODES:
                        raise HTTPException(
                            status_code=400,
                            detail="This short code is reserved and cannot be used"
                        )
                    
                    if not custom_code.isalnum():
                        raise HTTPException(
                            status_code=400,
                            detail="Custom code must contain only letters and numbers"
                        )

                    
                    if len(custom_code) < 3 or len(custom_code) > 10:
                        raise HTTPException(
                            status_code=400,
                            detail="Custom code must be between 3 and 10 characters"
                        )

                    cursor.execute(
                        "SELECT id FROM urls WHERE short_code = %s",
                        (custom_code,)
                    )

                    if cursor.fetchone():
                        raise HTTPException(
                            status_code=409,
                            detail="Custom short code already exists"
                        )

                    short_code = custom_code

                else:
                    while True:
                        short_code = generate_short_code()

                        cursor.execute(
                            "SELECT id FROM urls WHERE short_code = %s",
                            (short_code,)
                        )

                        if cursor.fetchone() is None:
                            break

                cursor.execute(
                    """
                    INSERT INTO urls (short_code, original_url)
                    VALUES (%s, %s)
                    """,
                    (short_code, original_url)
                )

        return {
            "original_url": original_url,
            "short_code": short_code,
            "short_url": f"{BASE_URL}/{short_code}"
        }

    except HTTPException:
        raise

    except Exception as error:
           print(f"Error shortening URL: {error}")
           raise HTTPException(
                 status_code=500,
                 detail="An internal server error occurred"
            )



@app.get("/urls")
def get_all_urls(skip: int = 0, limit: int = 10):
    if skip < 0:
        raise HTTPException(
            status_code=400,
            detail="Skip cannot be negative"
        )

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100"
        )

    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT short_code, original_url, clicks, created_at
                    FROM urls
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                    """,
                    (limit, skip)
                )

                results = cursor.fetchall()

                cursor.execute("SELECT COUNT(*) FROM urls")
                total_urls = cursor.fetchone()[0]

        return {
            "total_urls": total_urls,
            "returned_urls": len(results),
            "skip": skip,
            "limit": limit,
            "urls": [
                {
                    "short_code": row[0],
                    "original_url": row[1],
                    "total_clicks": row[2],
                    "created_at": row[3]
                }
                for row in results
            ]
        }

    except Exception as error:
        print(f"Error fetching URLs: {error}")
        raise HTTPException(
            status_code=500,
            detail="An internal server error occurred"
        )



@app.get("/analytics/{short_code}")
def get_analytics(short_code: str):
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT short_code, original_url, clicks, created_at
                    FROM urls
                    WHERE short_code = %s
                    """,
                    (short_code,)
                )

                result = cursor.fetchone()

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Short URL not found"
            )

        return {
            "short_code": result[0],
            "original_url": result[1],
            "total_clicks": result[2],
            "created_at": result[3]
        }

    except HTTPException:
        raise

    except Exception as error:
           print(f"Error fetching analytics: {error}")
           raise HTTPException(
                 status_code=500,
                 detail="An internal server error occurred"
            )



@app.delete("/urls/{short_code}")
def delete_url(short_code: str):
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    DELETE FROM urls
                    WHERE short_code = %s
                    RETURNING short_code
                    """,
                    (short_code,)
                )

                result = cursor.fetchone()

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Short URL not found"
            )

        return {
            "message": "URL deleted successfully",
            "short_code": result[0]
        }

    except HTTPException:
        raise

    except Exception as error:
        print(f"Error deleting URL: {error}")
        raise HTTPException(
            status_code=500,
            detail="An internal server error occurred"
        )



@app.get("/search")
def search_urls(query: str):
    if not query.strip():
        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty"
        )

    try:
        search_term = f"%{query.strip()}%"

        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT short_code, original_url, clicks, created_at
                    FROM urls
                    WHERE short_code ILIKE %s
                       OR original_url ILIKE %s
                    ORDER BY created_at DESC
                    """,
                    (search_term, search_term)
                )

                results = cursor.fetchall()

        return {
            "search_query": query,
            "total_results": len(results),
            "results": [
                {
                    "short_code": row[0],
                    "original_url": row[1],
                    "total_clicks": row[2],
                    "created_at": row[3]
                }
                for row in results
            ]
        }

    except Exception as error:
        print(f"Error searching URLs: {error}")
        raise HTTPException(
            status_code=500,
            detail="An internal server error occurred"
        )



@app.get("/stats")
def get_stats():
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        COUNT(*),
                        COALESCE(SUM(clicks), 0),
                        COALESCE(ROUND(AVG(clicks), 2), 0)
                    FROM urls
                    """
                )

                total_urls, total_clicks, average_clicks = cursor.fetchone()

                cursor.execute(
                    """
                    SELECT short_code, original_url, clicks
                    FROM urls
                    ORDER BY clicks DESC, created_at DESC
                    LIMIT 1
                    """
                )

                most_clicked = cursor.fetchone()

        return {
            "total_urls": total_urls,
            "total_clicks": total_clicks,
            "average_clicks_per_url": float(average_clicks),
            "most_clicked_url": (
                {
                    "short_code": most_clicked[0],
                    "original_url": most_clicked[1],
                    "clicks": most_clicked[2]
                }
                if most_clicked else None
            )
        }

    except Exception as error:
        print(f"Error fetching statistics: {error}")
        raise HTTPException(
            status_code=500,
            detail="An internal server error occurred"
        )




@app.get("/{short_code}")
def redirect_url(short_code: str):
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE urls
                    SET clicks = clicks + 1
                    WHERE short_code = %s
                    RETURNING original_url
                    """,
                    (short_code,)
                )

                result = cursor.fetchone()

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Short URL not found"
            )

        return RedirectResponse(url=result[0])

    except HTTPException:
        raise

    except Exception as error:
           print(f"Error redirecting URL: {error}")
           raise HTTPException(
                 status_code=500,
                 detail="An internal server error occurred"
           )
