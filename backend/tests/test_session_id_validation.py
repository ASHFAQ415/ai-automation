import pytest

from app.services.session_ids import (
    InvalidSessionId,
    PathEscapeError,
    resolve_inside,
    validate_session_id,
)

VALID = ["probe-session-1", "A", "x" * 64, "s_1-2"]
INVALID = [
    "../x", "..\\x", "a/b", "/abs/path", "C:\\x", "C:x",
    "x" * 65, "", "a b", " lead", "é", ".hidden", "a.b", "a\nb",
    "CON", "nul", "com1",
]


@pytest.mark.parametrize("sid", VALID)
def test_valid_session_ids_accepted(sid):
    assert validate_session_id(sid) == sid


@pytest.mark.parametrize("sid", INVALID)
def test_invalid_session_ids_rejected(sid):
    with pytest.raises(InvalidSessionId):
        validate_session_id(sid)


def test_non_string_rejected():
    with pytest.raises(InvalidSessionId):
        validate_session_id(None)


def test_resolve_inside_accepts_nested_relative_path(tmp_path):
    resolved = resolve_inside(tmp_path, "a/b.txt")
    assert resolved.is_relative_to(tmp_path.resolve())


@pytest.mark.parametrize("rel", ["../x", "a/../../x", "/abs", "C:x", "", ".", "a\\b", "a:b"])
def test_resolve_inside_rejects_escapes(tmp_path, rel):
    with pytest.raises(PathEscapeError):
        resolve_inside(tmp_path, rel)


def test_resolve_inside_rejects_symlink(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    root = tmp_path / "root"
    root.mkdir()
    link = root / "link"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("symlinks are not permitted on this system")
    with pytest.raises(PathEscapeError):
        resolve_inside(root, "link/x.txt")


def test_http_dispatch_rejects_bad_session_id_with_422(monkeypatch):
    """Verify that bad session_id returns 422 before run_dot is ever called."""
    from fastapi.testclient import TestClient
    import app.routers.dots as dots_router
    from main import app
    from app.config import settings

    monkeypatch.setattr(settings, "DOTS_EXECUTION_ENABLED", True)

    async def fail_if_called(*args, **kwargs):
        pytest.fail("run_dot was called despite invalid session_id")

    monkeypatch.setattr(dots_router, "run_dot", fail_if_called)
    client = TestClient(app)
    headers = {"X-Api-Key": settings.API_SECRET_KEY}

    resp = client.post(
        "/api/dots/dispatch",
        headers=headers,
        json={"dot_name": "lead", "user_message": "test", "session_id": "../escaped"},
    )
    assert resp.status_code == 422
