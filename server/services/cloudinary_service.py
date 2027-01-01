import cloudinary
import cloudinary.uploader
from server.config import settings

PUBLIC_ID_SEGMENT_COUNT = 2  # <resource_type>/<folder>/<public_id> -> last two segments

def init_cloudinary():
    if settings.CLOUDINARY_CLOUD_NAME:
        cloudinary.config(
            cloud_name=settings.CLOUDINARY_CLOUD_NAME,
            api_key=settings.CLOUDINARY_API_KEY,
            api_secret=settings.CLOUDINARY_API_SECRET,
            secure=True
        )

def upload_file_to_cloudinary(file_bytes: bytes, resource_type: str = "auto") -> str:
    if not settings.CLOUDINARY_CLOUD_NAME:
        raise ValueError("Cloudinary credentials are not configured in settings.")
        
    init_cloudinary()
    
    response = cloudinary.uploader.upload(
        file_bytes,
        resource_type=resource_type,
        folder="civic-pulse"
    )
    return response.get("secure_url") or response.get("url") or ""


def _extract_public_id_from_url(url: str) -> str | None:
    """Extract a Cloudinary public_id from a secure URL like
    https://res.cloudinary.com/<cloud>/<resource_type>/upload/v<version>/<public_id>.<ext>"""
    try:
        marker = "/upload/"
        idx = url.find(marker)
        if idx == -1:
            return None
        tail = url[idx + len(marker):]
        segments = [s for s in tail.split("/") if s]
        # Skip the delivery version segment (v1234567890)
        if segments and segments[0].startswith("v") and segments[0][1:].isdigit():
            segments = segments[1:]
        if not segments:
            return None
        public_id = "/".join(segments)
        # Strip file extension
        if "." in public_id.rsplit("/", 1)[-1]:
            public_id = public_id.rsplit(".", 1)[0]
        return public_id or None
    except Exception:
        return None


def delete_file_from_cloudinary(image_url_or_public_id: str) -> bool:
    """Best-effort Cloudinary deletion. Never raises — a Cloudinary failure
    must not block deleting the Firestore record."""
    if not image_url_or_public_id:
        return False
    if not settings.CLOUDINARY_CLOUD_NAME:
        return False

    init_cloudinary()

    public_id = image_url_or_public_id
    if image_url_or_public_id.startswith("http"):
        public_id = _extract_public_id_from_url(image_url_or_public_id)
        if not public_id:
            return False

    try:
        result = cloudinary.uploader.destroy(public_id)
        return bool(result.get("result") == "ok")
    except Exception as e:
        print(f"Cloudinary destroy failed for {public_id}: {e}")
        return False
