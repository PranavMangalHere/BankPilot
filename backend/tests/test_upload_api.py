import pytest

from tests.test_file_storage import JPG, PNG

URL = "/api/upload/photo"


@pytest.fixture
def user_with_profile(client, make_user):
    headers, user_id = make_user()
    client.post(
        "/api/profiles/create", json={"first_name": "A", "last_name": "B"}, headers=headers
    )
    return headers


def upload(client, headers, content=PNG, filename="me.png", content_type="image/png"):
    return client.post(
        URL, files={"file": (filename, content, content_type)}, headers=headers
    )


def test_upload_stores_file_and_relative_path_on_profile(client, storage, user_with_profile):
    r = upload(client, user_with_profile)
    assert r.status_code == 200
    path = r.json()["profile_photo_url"]
    assert path.startswith("photos/") and not path.startswith("/")
    assert (storage._root / path).read_bytes() == PNG
    me = client.get("/api/profiles/me", headers=user_with_profile).json()
    assert me["profile_photo_url"] == path


def test_client_filename_is_ignored(client, storage, user_with_profile):
    r = upload(client, user_with_profile, filename="../../etc/passwd.png")
    path = r.json()["profile_photo_url"]
    assert "passwd" not in path and ".." not in path
    assert not (storage._root.parent / "etc").exists()


def test_content_is_checked_not_declared_type(client, storage, user_with_profile):
    r = upload(client, user_with_profile, content=b"<?php echo 1;", filename="x.png")
    assert r.status_code == 415


def test_oversized_rejected(client, storage, user_with_profile):
    r = upload(client, user_with_profile, content=PNG + b"0" * 2000)
    assert r.status_code == 413


def test_replacing_photo_deletes_old_file(client, storage, user_with_profile):
    first = upload(client, user_with_profile).json()["profile_photo_url"]
    second = upload(client, user_with_profile, content=JPG).json()["profile_photo_url"]
    assert first != second
    assert not (storage._root / first).exists()
    assert (storage._root / second).exists()


def test_requires_auth(client, storage):
    assert client.post(URL, files={"file": ("a.png", PNG, "image/png")}).status_code == 401


def test_requires_profile(client, storage, make_user):
    headers, _ = make_user()
    assert upload(client, headers).status_code == 404


def test_missing_file_is_422(client, storage, user_with_profile):
    assert client.post(URL, headers=user_with_profile).status_code == 422
