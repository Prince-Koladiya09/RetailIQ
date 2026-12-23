import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .db import engine, uid
from .routes import router

app = FastAPI(title="RetailIQ", version="1.0")


@app.middleware("http")
async def trace(request: Request, call_next):
    request.state.id = uid()
    try:
        response = await call_next(request)
    except Exception:
        response = error(request, 500, "Internal failure")
    response.headers["X-Request-ID"] = request.state.id
    logging.getLogger("uvicorn.error").info(
        "request=%s status=%s", request.state.id, response.status_code
    )
    return response


def error(request, status, message):
    return JSONResponse(
        dict(code=f"HTTP_{status}", message=message, details={}, request_id=request.state.id),
        status_code=status,
    )


@app.exception_handler(HTTPException)
@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    if isinstance(exc, HTTPException):
        return error(request, exc.status_code, exc.detail)
    return error(request, 422, "Invalid request")


@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    try:
        with engine.connect() as c:
            c.execute(text("select 1 from memberships"))
    except Exception:
        raise HTTPException(503, "Migration required or database unavailable")
    return live()


app.include_router(router)
