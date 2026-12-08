import io

from fastapi import APIRouter, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from ..config import settings
from ..services.image_search import image_search_service

router = APIRouter(prefix="/api/search", tags=["Tìm kiếm bằng ảnh"])


@router.post("/image")
async def search_by_image(file: UploadFile = File(...)):
    raw = await file.read(settings.max_image_bytes + 1)
    if len(raw) > settings.max_image_bytes:
        raise HTTPException(413, "Ảnh vượt quá giới hạn 8 MB")
    try:
        image = Image.open(io.BytesIO(raw)); image.verify()
        image = Image.open(io.BytesIO(raw))
    except (UnidentifiedImageError, OSError):
        raise HTTPException(400, "File tải lên không phải ảnh hợp lệ")
    return image_search_service.search(image)
