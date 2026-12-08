from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_photo_storage
from app.models import User
from app.schemas.upload import PhotoUploadOut
from app.utils.db_helpers import get_profile_by_user_id, save
from app.utils.file_storage import FileTooLarge, PhotoStorage, UploadRejected

router = APIRouter(prefix="/api/upload", tags=["Upload"])

_REJECTION_STATUS = {
    FileTooLarge: status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
}


@router.post("/photo", response_model=PhotoUploadOut)
async def upload_photo(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    storage: PhotoStorage = Depends(get_photo_storage),
    db: Session = Depends(get_db),
):
    profile = get_profile_by_user_id(db, current_user.user_id)
    if profile is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Create a profile first")

    # Read at most one byte over the limit so huge uploads never fill memory.
    data = await file.read(storage.max_bytes + 1)
    try:
        relative_path = storage.save(data)
    except UploadRejected as exc:
        code = _REJECTION_STATUS.get(type(exc), status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)
        raise HTTPException(code, str(exc)) from exc

    old_path, profile.profile_photo_url = profile.profile_photo_url, relative_path
    save(db, profile)
    storage.delete(old_path)
    return {"profile_photo_url": relative_path}
