from pydantic import BaseModel


class PhotoUploadOut(BaseModel):
    profile_photo_url: str  # relative to the upload root, e.g. "photos/<uuid>.png"
