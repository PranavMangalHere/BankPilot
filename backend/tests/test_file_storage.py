import pytest

from app.utils.file_storage import (
    FileTooLarge,
    PhotoStorage,
    UnsupportedFileType,
    detect_image_extension,
)

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20
JPG = b"\xff\xd8\xff\xe0" + b"0" * 20
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"0" * 20


@pytest.mark.parametrize(
    "data, ext", [(PNG, ".png"), (JPG, ".jpg"), (WEBP, ".webp"), (b"GIF89a", None), (b"", None)]
)
def test_detect_extension(data, ext):
    assert detect_image_extension(data) == ext


def test_save_uses_generated_name_under_photos(tmp_path):
    store = PhotoStorage(tmp_path, 1024)
    rel = store.save(PNG)
    assert rel.startswith("photos/") and rel.endswith(".png")
    assert (tmp_path / rel).read_bytes() == PNG


def test_names_are_unique(tmp_path):
    store = PhotoStorage(tmp_path, 1024)
    assert store.save(PNG) != store.save(PNG)


def test_rejects_oversized_and_wrong_type(tmp_path):
    store = PhotoStorage(tmp_path, 30)
    with pytest.raises(FileTooLarge):
        store.save(PNG + b"0" * 100)
    with pytest.raises(UnsupportedFileType):
        store.save(b"<script>alert(1)</script>")
    assert not list(tmp_path.rglob("*.*"))  # nothing written


def test_delete_removes_file_and_ignores_missing(tmp_path):
    store = PhotoStorage(tmp_path, 1024)
    rel = store.save(PNG)
    store.delete(rel)
    assert not (tmp_path / rel).exists()
    store.delete(rel)
    store.delete(None)


def test_delete_never_escapes_root(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("keep")
    PhotoStorage(root, 1024).delete("../secret.txt")
    assert outside.exists()
