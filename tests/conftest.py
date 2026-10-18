import pytest

from app import create_app


@pytest.fixture
def app_instance(tmp_path):
    """Create and configure a new app instance for each test."""
    test_db_path = tmp_path / "test.db"
    log_dir = tmp_path / "logs"

    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{test_db_path}",
        "LOG_DIR": str(log_dir),
        "FILM_STREAM_DATABASE": str(tmp_path / "films.db"),
        "FILM_STREAM_VIDEO_DIR": str(tmp_path / "video"),
        # Avoid CSRF or other side-effects if forms are introduced later
        "WTF_CSRF_ENABLED": False,
    }

    app = create_app(config)
    # DB is created and seeded in app factory
    yield app


@pytest.fixture
def client(app_instance):
    return app_instance.test_client()
