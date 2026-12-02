from fastapi import FastAPI
from starlette.requests import Request

from stockk.bootstrap.app import create_app
from stockk.core.config import Settings
from stockk.interfaces.api.dependencies import get_settings


def test_create_app_registers_health_route() -> None:
    settings = Settings(app_name="Research", environment="test")
    app = create_app(settings)

    paths = app.openapi()["paths"]
    assert "get" in paths["/health"]
    assert "get" in paths["/ready"]
    assert app.state.settings is settings
    request = Request({"type": "http", "app": app, "state": {}})
    assert get_settings(request) is settings


def test_main_exposes_asgi_application() -> None:
    from stockk.main import app

    assert isinstance(app, FastAPI)
