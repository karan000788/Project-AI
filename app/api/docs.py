"""API documentation routes. /api/docs is the only HTML page in this backend."""

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse, Response

from app.dependencies import get_request_id
from app.errors import AppError, ErrorCode
from app.responses import build_base_headers

router = APIRouter(include_in_schema=False)

OPENAPI_PATH = Path(__file__).resolve().parents[2] / "docs" / "openapi.yaml"

# Scalar is loaded from a CDN; the OpenAPI file itself is served locally.
DOCS_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta name="robots" content="noindex, nofollow" />
    <title>BookAnything API Reference</title>
  </head>
  <body>
    <div id="app"></div>
    <script id="api-reference" data-url="/api/docs/openapi"></script>
    <script src="https://cdn.jsdelivr.net/npm/@scalar/api-reference"></script>
  </body>
</html>
"""


@router.get("/api/docs")
async def get_docs(request_id: Annotated[str, Depends(get_request_id)]) -> HTMLResponse:
    return HTMLResponse(content=DOCS_HTML, headers=build_base_headers(request_id))


@router.get("/api/docs/openapi")
async def get_openapi_yaml(
    request_id: Annotated[str, Depends(get_request_id)],
) -> Response:
    try:
        yaml_text = OPENAPI_PATH.read_text(encoding="utf-8")
    except OSError as error:
        raise AppError(
            ErrorCode.NOT_CONFIGURED,
            message="OpenAPI document has not been generated yet.",
            cause=error,
        ) from error

    return Response(
        content=yaml_text,
        media_type="application/yaml; charset=utf-8",
        headers=build_base_headers(request_id),
    )
