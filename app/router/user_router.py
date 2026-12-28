from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request, Form, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional
from datetime import date

from app.core.db.database import get_db

from app.constants import AnsiColor, String
from app.schema import GlobalResponse, SettingsUserUpdateRequest
from app.services import UserServices

from app.utils.cloudinary_storage import CloudinaryStorage



user_router = APIRouter()



ALLOWED_TYPES = ["image/jpeg", "image/jpg", "image/png", "image/webp"]
MAX_SIZE = 5 * 1024 * 1024  # 5MB



# ==============================================================================

@user_router.get("/profile", response_model=GlobalResponse)
async def get_profile(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    userServices = UserServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return userServices.get_profile()


@user_router.patch("/settings", response_model=GlobalResponse)
async def update_user_settings(
    payload: SettingsUserUpdateRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    userServices = UserServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )
    return userServices.update_settings(payload)
    



# ==============================================================================

# @user_router.get("/edit-info", response_model=GlobalResponse)
# async def edit_info(
#     request: Request,
#     background_tasks: BackgroundTasks,
#     db: Session = Depends(get_db)
# ):
#     userServices = UserServices(
#         db=db,
#         background_tasks=background_tasks,
#         request=request,
#     )

#     return userServices.edit_info()




# ==============================================================================

@user_router.post("/profile/update")
async def update_profile(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),

    full_name: Optional[str] = Form(None),
    gender: Optional[str] = Form(None),
    date_of_birth: Optional[date] = Form(None),
    address: Optional[str] = Form(None),
    profile_picture: Optional[UploadFile] = File(None)
):
    userServices = UserServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return userServices.update_profile(
        full_name=full_name,
        profile_picture=profile_picture,
        gender=gender,
        date_of_birth=date_of_birth,
        address=address
    )




# ==============================================================================

@user_router.post("/image-upload")
async def upload_image(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    file: UploadFile = File(...)
):
    # type check
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG, WEBP images allowed"
        )

    # size check
    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(0)

    if size > MAX_SIZE:
        raise HTTPException(
            status_code=400,
            detail="Image size must be under 5MB"
        )

    try:
        cloudinaryStorage = CloudinaryStorage(db=db)

        result = cloudinaryStorage.upload_file(
            file_path=file.file,
            public_id=f"{file.filename}",
            file_type="image"
        )

        return GlobalResponse(
            success=True,
            message="Image uploaded successfully",
            data={
                "img_url": result["secure_url"],
            }
        )

    except Exception as e:
        print(f"{AnsiColor.RED}ERROR{AnsiColor.RESET}:     {e}")
        raise HTTPException(status_code=500, detail=String.SERVER_ERROR)




# ==============================================================================

@user_router.post("/kyc/submit")
async def totp_enable(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),

    date_of_birth: str = Form(...),
    user_gender: str = Form(...),
    document_number: str = Form(...),
    document_type: str = Form(...),
    front_image: UploadFile = File(...),
    back_image: UploadFile = File(...),
    user_face_image: UploadFile = File(...)
):
    userServices = UserServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return userServices.kyc_submit(
        document_type=document_type,
        date_of_birth=date_of_birth,
        user_gender=user_gender,
        document_number=document_number,
        front_image=front_image,
        back_image=back_image,
        user_face_image=user_face_image
    )




# ==============================================================================
# ==============================================================================
