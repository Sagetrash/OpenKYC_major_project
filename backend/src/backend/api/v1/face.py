# noqa: EXE002
import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from backend.db.database import get_db

from backend.models.face import FaceVerifyResponse
from backend.services.face_service import verify_faces
from backend.services.session_service import get_open_session, record_face

logger = logging.getLogger(__name__)
router = APIRouter(prefix='/face', tags=["face"])

@router.post(
    "/verify",
    response_model=FaceVerifyResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify Id and Live Face",
)
async def face_verification(
    id_file: UploadFile = File(...),
    selfie_file: UploadFile = File(...),
    session_id: str | None = Form(None),
    db: Session = Depends(get_db),
) -> FaceVerifyResponse:
    """Accepts an Id Image and the live selfie to determine face similarity"""
    for f in (id_file, selfie_file):
        if not f.content_type or not f.content_type.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail = "File provided must be a valid image"
            )
    try:
        id_bytes = await id_file.read()
        selfie_bytes = await selfie_file.read()
        session = get_open_session(db, session_id) if session_id else None
        verification_result = verify_faces(id_bytes,selfie_bytes)
        if session:
            record_face(db, session, verification_result.similarity, verification_result.match, verification_result.error)
        return verification_result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error verifying faces: {e!s}",exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail = f"Internal server error: {e!s}",
        )