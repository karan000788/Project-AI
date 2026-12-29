"""Small FastAPI dependencies shared by the route modules."""

from fastapi import Request

from app.config import Settings


def get_request_id(request: Request) -> str:
    """Returns the request ID created by RequestContextMiddleware."""
    request_id: str = request.state.request_id
    return request_id


def get_app_settings(request: Request) -> Settings:
    """Returns the Settings object attached to this app instance."""
    settings: Settings = request.app.state.settings
    return settings
