"""Safe storage for uploaded profile photos. No HTTP concerns in here."""
import uuid
from pathlib import Path

# Detected from file content (magic bytes); the client's filename and
# Content-Type header are never trusted.
_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"\xff\xd8\xff", ".jpg"),
    (b"\x89PNG\r\n\x1a\n", ".png"),
)


class UploadRejected(Exception):
    """Base class for uploads that fail validation."""


class FileTooLarge(UploadRejected):
    pass


class UnsupportedFileType(UploadRejected):
    pass


def detect_image_extension(data: bytes) -> str | None:
    for magic, extension in _SIGNATURES:
        if data.startswith(magic):
            return extension
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


class PhotoStorage:
    SUBDIR = "photos"

    def __init__(self, root: Path, max_bytes: int):
        self._root = root
        self._max_bytes = max_bytes

    @property
    def max_bytes(self) -> int:
        return self._max_bytes

    def save(self, data: bytes) -> str:
        """Validate and store; return the path relative to the upload root."""
        if len(data) > self._max_bytes:
            raise FileTooLarge(f"File exceeds {self._max_bytes} bytes")
        extension = detect_image_extension(data)
        if extension is None:
            raise UnsupportedFileType("Only JPEG, PNG or WebP images are allowed")

        relative = f"{self.SUBDIR}/{uuid.uuid4().hex}{extension}"
        target = self._root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return relative

    def delete(self, relative_path: str | None) -> None:
        """Remove a stored file; ignores missing files and paths outside the root."""
        if not relative_path:
            return
        target = (self._root / relative_path).resolve()
        if target.is_relative_to(self._root.resolve()):
            target.unlink(missing_ok=True)
