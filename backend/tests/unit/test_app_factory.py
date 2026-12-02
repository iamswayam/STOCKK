from stockk.bootstrap.app import create_app


def test_create_app_registers_health_route() -> None:
    app = create_app()

    assert "get" in app.openapi()["paths"]["/health"]
