"""Hosted mode: sign-in, per-user isolation, signed downloads, rate limit."""

import json
import time
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.services import auth_service

SUPABASE_URL = "https://example.supabase.co"
JWT_SECRET = "test-secret-that-is-at-least-32-bytes-long"


def _token(sub: str, *, secret: str = JWT_SECRET, expires_in: int = 3600, **overrides) -> str:
    claims = {
        "sub": sub,
        "aud": "authenticated",
        "iss": f"{SUPABASE_URL}/auth/v1",
        "exp": int(time.time()) + expires_in,
    }
    claims.update(overrides)
    return jwt.encode(claims, secret, algorithm="HS256")


def _auth(sub: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {_token(sub)}"}


@pytest.fixture
def hosted(monkeypatch):
    monkeypatch.setattr(settings, "auth_required", True)
    monkeypatch.setattr(settings, "supabase_url", SUPABASE_URL)
    monkeypatch.setattr(settings, "supabase_jwt_secret", JWT_SECRET)
    monkeypatch.setattr(settings, "download_token_secret", "download-secret")
    auth_service.rate_limiter.reset()
    yield
    auth_service.rate_limiter.reset()


@pytest.fixture
def client(workspace):
    with TestClient(app) as test_client:
        yield test_client


def _upload(client: TestClient, path: Path, headers: dict | None = None):
    with path.open("rb") as handle:
        return client.post(
            "/api/v1/files/upload",
            files={"file": (path.name, handle, "application/pdf")},
            headers=headers or {},
        )


def _rotate(client: TestClient, file_id: str, headers: dict | None = None):
    return client.post(
        "/api/v1/tools/rotate",
        json={"file_id": file_id, "rotation": 90},
        headers=headers or {},
    )


def test_auth_off_behaves_as_before(client, make_pdf):
    upload = _upload(client, make_pdf("doc.pdf", pages=2))
    assert upload.status_code == 200

    result = _rotate(client, upload.json()["file_id"])
    assert result.status_code == 200
    assert result.json()["download_token"] is None

    download = client.get(f"/api/v1/results/{result.json()['result_id']}/download")
    assert download.status_code == 200
    assert download.content.startswith(b"%PDF")


def test_health_stays_open(hosted, client):
    assert client.get("/health").status_code == 200


@pytest.mark.parametrize(
    "header",
    [
        None,
        "Bearer not-a-jwt",
        f"Bearer {_token('user-a', secret='wrong-secret-that-is-also-32-bytes-long')}",
        f"Bearer {_token('user-a', expires_in=-60)}",
        f"Bearer {_token('user-a', aud='anon')}",
        f"Bearer {_token('user-a', iss='https://other.supabase.co/auth/v1')}",
        f"Basic {_token('user-a')}",
    ],
)
def test_requests_without_a_valid_token_are_refused(hosted, client, make_pdf, header):
    headers = {"Authorization": header} if header else {}
    response = _upload(client, make_pdf("doc.pdf"), headers)

    assert response.status_code == 401
    assert response.json() == {"detail": "Sign in to use this tool."}


def test_owner_can_process_and_download(hosted, client, make_pdf):
    upload = _upload(client, make_pdf("doc.pdf", pages=2), _auth("user-a"))
    assert upload.status_code == 200

    result = _rotate(client, upload.json()["file_id"], _auth("user-a"))
    assert result.status_code == 200
    body = result.json()
    assert body["download_token"]

    download = client.get(
        f"/api/v1/results/{body['result_id']}/download", headers=_auth("user-a")
    )
    assert download.status_code == 200
    assert download.content.startswith(b"%PDF")


def test_other_user_cannot_use_an_upload(hosted, client, make_pdf):
    upload = _upload(client, make_pdf("doc.pdf"), _auth("user-a"))
    file_id = upload.json()["file_id"]

    stolen = _rotate(client, file_id, _auth("user-b"))
    missing = _rotate(client, "0" * 32, _auth("user-b"))

    assert stolen.status_code == missing.status_code == 400
    assert stolen.json() == missing.json() == {"detail": "File not found or expired."}


def test_other_user_cannot_download_a_result(hosted, client, make_pdf):
    upload = _upload(client, make_pdf("doc.pdf"), _auth("user-a"))
    result_id = _rotate(client, upload.json()["file_id"], _auth("user-a")).json()[
        "result_id"
    ]

    stolen = client.get(f"/api/v1/results/{result_id}/download", headers=_auth("user-b"))
    missing = client.get(f"/api/v1/results/{'0' * 32}/download", headers=_auth("user-b"))

    assert stolen.status_code == missing.status_code == 400
    assert stolen.json() == {"detail": "Result not found or expired."}


def test_download_without_any_credential_is_refused(hosted, client, make_pdf):
    upload = _upload(client, make_pdf("doc.pdf"), _auth("user-a"))
    result_id = _rotate(client, upload.json()["file_id"], _auth("user-a")).json()[
        "result_id"
    ]

    response = client.get(f"/api/v1/results/{result_id}/download")
    assert response.status_code == 401


def _processed(client, make_pdf) -> dict:
    upload = _upload(client, make_pdf("doc.pdf"), _auth("user-a"))
    return _rotate(client, upload.json()["file_id"], _auth("user-a")).json()


def test_signed_link_downloads_without_a_header(hosted, client, make_pdf):
    body = _processed(client, make_pdf)
    url = f"/api/v1/results/{body['result_id']}/download"

    download = client.get(url, params={"token": body["download_token"]})
    preview = client.get(url, params={"token": body["download_token"], "preview": True})

    assert download.status_code == 200
    assert download.content.startswith(b"%PDF")
    assert preview.status_code == 200


def test_tampered_signed_link_is_refused(hosted, client, make_pdf):
    body = _processed(client, make_pdf)
    expiry, signature = body["download_token"].split(".")
    flipped = ("0" if signature[0] != "0" else "1") + signature[1:]

    for token in (f"{expiry}.{flipped}", f"{int(expiry) + 1}.{signature}", "garbage", ""):
        response = client.get(
            f"/api/v1/results/{body['result_id']}/download", params={"token": token}
        )
        assert response.status_code == 401, token


def test_expired_signed_link_is_refused(hosted, client, make_pdf):
    body = _processed(client, make_pdf)
    expiry = int(time.time()) - 1
    token = f"{expiry}.{auth_service._signature(body['result_id'], 'user-a', expiry)}"

    response = client.get(
        f"/api/v1/results/{body['result_id']}/download", params={"token": token}
    )
    assert response.status_code == 401


def test_signed_link_for_another_owner_is_refused(hosted, client, make_pdf):
    body = _processed(client, make_pdf)
    expiry = int(time.time()) + 600
    token = f"{expiry}.{auth_service._signature(body['result_id'], 'user-b', expiry)}"

    response = client.get(
        f"/api/v1/results/{body['result_id']}/download", params={"token": token}
    )
    assert response.status_code == 401


def test_signed_link_does_not_open_another_result(hosted, client, make_pdf):
    first = _processed(client, make_pdf)
    second = _processed(client, make_pdf)

    response = client.get(
        f"/api/v1/results/{second['result_id']}/download",
        params={"token": first["download_token"]},
    )
    assert response.status_code == 401


def test_rate_limit_per_user(hosted, client, monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_per_minute", 3)

    for _ in range(3):
        assert _rotate(client, "0" * 32, _auth("user-a")).status_code == 400

    limited = _rotate(client, "0" * 32, _auth("user-a"))
    assert limited.status_code == 429
    assert limited.json() == {"detail": "Too many requests. Wait a minute and try again."}

    # Another user has their own budget.
    assert _rotate(client, "0" * 32, _auth("user-b")).status_code == 400


def test_youtube_is_off_when_disabled(hosted, client, monkeypatch):
    monkeypatch.setattr(settings, "enable_youtube", False)

    for path in ("youtube-info", "youtube-download"):
        response = client.post(
            f"/api/v1/tools/{path}",
            json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "height": 720},
            headers=_auth("user-a"),
        )
        assert response.status_code == 404
        assert response.json() == {"detail": "Not found"}


def test_unchecked_uploads_are_capped_when_configured(client, monkeypatch):
    monkeypatch.setattr(settings, "max_unchecked_upload_bytes", 1024 * 1024)

    small = client.post(
        "/api/v1/files/upload?kind=any",
        files={"file": ("small.bin", b"x" * 1024, "application/octet-stream")},
    )
    large = client.post(
        "/api/v1/files/upload?kind=any",
        files={"file": ("large.bin", b"x" * (1024 * 1024 + 1), "application/octet-stream")},
    )

    assert small.status_code == 200
    assert large.status_code == 400
    assert large.json() == {"detail": "File exceeds the 1 MB limit."}


def test_signing_keys_verify_when_no_legacy_secret(hosted, client, make_pdf, monkeypatch):
    """New Supabase projects sign with asymmetric keys published as JWKS."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
    public_jwk["kid"] = "test-key"

    class FakeJwksClient:
        def get_signing_key_from_jwt(self, token):
            return jwt.PyJWK.from_dict(public_jwk, algorithm="RS256")

    monkeypatch.setattr(settings, "supabase_jwt_secret", None)
    monkeypatch.setattr(auth_service, "_jwks_client", lambda url: FakeJwksClient())

    claims = {
        "sub": "user-a",
        "aud": "authenticated",
        "iss": f"{SUPABASE_URL}/auth/v1",
        "exp": int(time.time()) + 3600,
    }
    good = jwt.encode(claims, private_key, algorithm="RS256", headers={"kid": "test-key"})
    forged = _token("user-a")

    assert _upload(client, make_pdf("doc.pdf"), {"Authorization": f"Bearer {good}"}).status_code == 200
    assert _upload(client, make_pdf("doc.pdf"), {"Authorization": f"Bearer {forged}"}).status_code == 401


def _invited_auth(sub: str, email: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {_token(sub, email=email)}"}


@pytest.mark.parametrize(
    ("email", "allowed"),
    [
        ("friend@example.com", True),
        ("Friend@Example.com", True),
        ("anyone@team.org", True),
        ("stranger@example.com", False),
        ("someone@evilteam.org", False),
        (None, False),
    ],
)
def test_invite_list_matches_addresses_and_domains(monkeypatch, email, allowed):
    monkeypatch.setattr(settings, "allowed_emails", ["friend@example.com", "@team.org"])
    assert auth_service.email_allowed(email) is allowed


def test_empty_invite_list_lets_everyone_in(monkeypatch):
    monkeypatch.setattr(settings, "allowed_emails", [])
    assert auth_service.email_allowed("anyone@anywhere.com")
    assert auth_service.email_allowed(None)


def test_uninvited_account_gets_403(hosted, monkeypatch, client, make_pdf):
    monkeypatch.setattr(settings, "allowed_emails", ["friend@example.com"])

    refused = _upload(client, make_pdf("doc.pdf"), _invited_auth("user-x", "stranger@example.com"))
    assert refused.status_code == 403
    assert "invite" in refused.json()["detail"]

    accepted = _upload(client, make_pdf("doc.pdf"), _invited_auth("user-y", "friend@example.com"))
    assert accepted.status_code == 200


def test_uninvited_account_cannot_download(hosted, monkeypatch, client, make_pdf):
    owner_headers = _invited_auth("user-y", "friend@example.com")
    upload = _upload(client, make_pdf("doc.pdf"), owner_headers)
    result = _rotate(client, upload.json()["file_id"], owner_headers)
    result_id = result.json()["result_id"]

    monkeypatch.setattr(settings, "allowed_emails", ["friend@example.com"])
    stranger = client.get(
        f"/api/v1/results/{result_id}/download",
        headers=_invited_auth("user-x", "stranger@example.com"),
    )
    assert stranger.status_code == 403


@pytest.fixture
def seats(hosted, monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "allowed_emails", ["friend@example.com"])
    monkeypatch.setattr(settings, "open_seats", 2)
    monkeypatch.setattr(settings, "seat_emails", ["@gmail.com"])
    monkeypatch.setattr(settings, "seat_file", tmp_path / "seats.json")
    auth_service.seat_registry.reset()
    yield tmp_path / "seats.json"
    auth_service.seat_registry.reset()


def test_open_seats_go_first_come_first_served(seats, client, make_pdf):
    first = _upload(client, make_pdf("doc.pdf"), _invited_auth("user-a", "a@gmail.com"))
    second = _upload(client, make_pdf("doc.pdf"), _invited_auth("user-b", "b@gmail.com"))
    late = _upload(client, make_pdf("doc.pdf"), _invited_auth("user-c", "c@gmail.com"))
    again = _upload(client, make_pdf("doc.pdf"), _invited_auth("user-a", "a@gmail.com"))
    invited = _upload(client, make_pdf("doc.pdf"), _invited_auth("user-y", "friend@example.com"))

    assert [first.status_code, second.status_code, late.status_code] == [200, 200, 403]
    assert again.status_code == 200
    assert invited.status_code == 200
    stored = json.loads(seats.read_text())
    assert {owner: seat["email"] for owner, seat in stored.items()} == {
        "user-a": "a@gmail.com",
        "user-b": "b@gmail.com",
    }
    assert seats.stat().st_mode & 0o777 == 0o600


def test_open_seats_only_take_matching_emails(seats, client, make_pdf):
    refused = _upload(client, make_pdf("doc.pdf"), _invited_auth("user-x", "x@outlook.com"))
    assert refused.status_code == 403
    assert not seats.exists()


def test_open_seats_survive_a_restart(seats, client, make_pdf):
    _upload(client, make_pdf("doc.pdf"), _invited_auth("user-a", "a@gmail.com"))
    _upload(client, make_pdf("doc.pdf"), _invited_auth("user-b", "b@gmail.com"))
    auth_service.seat_registry.reset()

    late = _upload(client, make_pdf("doc.pdf"), _invited_auth("user-c", "c@gmail.com"))
    holder = _upload(client, make_pdf("doc.pdf"), _invited_auth("user-b", "b@gmail.com"))
    assert late.status_code == 403
    assert holder.status_code == 200


def _seat_auth(sub: str, email: str, signed_in_at: float) -> dict[str, str]:
    amr = [{"method": "oauth", "timestamp": int(signed_in_at)}]
    return {"Authorization": f"Bearer {_token(sub, email=email, amr=amr)}"}


def _store_seats(seats: Path, holders: dict) -> None:
    seats.write_text(json.dumps(holders))
    auth_service.seat_registry.reset()


def test_ended_seat_signs_the_old_session_out(seats, client, make_pdf):
    two_days_ago = time.time() - 49 * 3600
    _store_seats(seats, {"user-a": {"email": "a@gmail.com", "taken_at": int(two_days_ago)}})

    stale = _upload(client, make_pdf("doc.pdf"), _seat_auth("user-a", "a@gmail.com", two_days_ago))
    assert stale.status_code == 401
    assert stale.json()["detail"] == auth_service.SEAT_EXPIRED


def test_signing_in_again_after_the_seat_ends_takes_a_fresh_one(seats, client, make_pdf):
    two_days_ago = time.time() - 49 * 3600
    _store_seats(seats, {"user-a": {"email": "a@gmail.com", "taken_at": int(two_days_ago)}})

    fresh = _upload(client, make_pdf("doc.pdf"), _seat_auth("user-a", "a@gmail.com", time.time()))
    assert fresh.status_code == 200
    assert json.loads(seats.read_text())["user-a"]["taken_at"] > two_days_ago


def test_ended_seats_free_room_for_new_users(seats, client, make_pdf):
    two_days_ago = int(time.time() - 49 * 3600)
    _store_seats(
        seats,
        {
            "user-a": {"email": "a@gmail.com", "taken_at": two_days_ago},
            "user-b": {"email": "b@gmail.com", "taken_at": two_days_ago},
        },
    )

    newcomer = _upload(client, make_pdf("doc.pdf"), _seat_auth("user-c", "c@gmail.com", time.time()))
    assert newcomer.status_code == 200


def test_live_seats_are_not_extended_or_shared_when_full(seats, client, make_pdf):
    now = time.time()
    _store_seats(
        seats,
        {
            "user-a": {"email": "a@gmail.com", "taken_at": int(now - 3600)},
            "user-b": {"email": "b@gmail.com", "taken_at": int(now - 3600)},
        },
    )

    again = _upload(client, make_pdf("doc.pdf"), _seat_auth("user-a", "a@gmail.com", now))
    late = _upload(client, make_pdf("doc.pdf"), _seat_auth("user-c", "c@gmail.com", now))
    assert again.status_code == 200
    assert late.status_code == 403
    assert json.loads(seats.read_text())["user-a"]["taken_at"] == int(now - 3600)


def test_seats_from_the_old_file_format_count_as_ended(seats, client, make_pdf):
    _store_seats(seats, {"user-a": "a@gmail.com", "user-b": "b@gmail.com"})

    newcomer = _upload(client, make_pdf("doc.pdf"), _seat_auth("user-c", "c@gmail.com", time.time()))
    assert newcomer.status_code == 200
