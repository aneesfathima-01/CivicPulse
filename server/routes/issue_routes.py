import re

import firebase_admin
from fastapi import APIRouter, Header, HTTPException
from firebase_admin import auth, credentials, firestore

from server.config import settings
from server.services.cloudinary_service import delete_file_from_cloudinary

router = APIRouter(prefix="/api/v1/issues", tags=["Issues"])

_bearer_re = re.compile(r"^Bearer\s+(.+)$", re.IGNORECASE)

_firebase_app = None


def _init_firebase():
    """Lazily initialize Firebase Admin. Supports GOOGLE_APPLICATION_CREDENTIALS
    (path to a service-account JSON) or FIREBASE_SERVICE_ACCOUNT_JSON (raw JSON)."""
    global _firebase_app
    if _firebase_app is not None:
        return _firebase_app

    import os
    import json

    service_account_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON", "").strip()
    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "").strip()

    cred = None
    if service_account_json:
        cred = credentials.Certificate(json.loads(service_account_json))
    elif credentials_path:
        cred = credentials.Certificate(credentials_path)
    else:
        # Fall back to Application Default Credentials (Render: workload identity etc.)
        cred = credentials.ApplicationDefault()

    _firebase_app = firebase_admin.initialize_app(cred)
    return _firebase_app


def _get_token_from_header(authorization: str) -> dict:
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header.")

    match = _bearer_re.match(authorization)
    if not match:
        raise HTTPException(status_code=401, detail="Authorization header must be a Bearer token.")

    _init_firebase()
    try:
        return auth.verify_id_token(match.group(1))
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired Firebase ID token.")


def _delete_issue(issue_id: str, token: dict):
    uid = token.get("uid")
    email = (token.get("email") or "").lower()
    is_admin = bool(email) and email in settings.ADMIN_EMAILS

    db = firestore.client()
    doc_ref = db.collection("reports").document(issue_id)
    snapshot = doc_ref.get()
    if not snapshot.exists:
        raise HTTPException(status_code=404, detail="Issue not found.")

    data = snapshot.to_dict() or {}
    reporter_id = data.get("reporterId")
    if not is_admin and reporter_id != uid:
        raise HTTPException(status_code=403, detail="You are not allowed to delete this issue.")

    # Best-effort media cleanup — never block the DB delete on Cloudinary errors
    media_url = data.get("mediaURL") or ""
    if media_url:
        delete_file_from_cloudinary(media_url)

    doc_ref.delete()
    return {"success": True, "message": "Issue deleted successfully.", "id": issue_id}


@router.delete("/{issue_id}")
async def delete_issue(issue_id: str, authorization: str | None = Header(default=None)):
    token = _get_token_from_header(authorization)
    return _delete_issue(issue_id, token)
