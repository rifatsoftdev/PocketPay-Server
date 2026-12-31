
from typing import Optional
from fastapi import HTTPException, Request, BackgroundTasks, UploadFile, status
from sqlalchemy.orm import Session
from datetime import date, datetime, time

from app.core.logger import app_logger
from app.constants import AnsiColor, String
from app.enums import KYCStatus, Gender, DocumentType
from app.schema import GlobalResponse, SettingsUserResponse, SettingsUserUpdateRequest, UserProfileResponse, AccountProfileResponse, SessionUserResponse
from app.models import AccountTable, SettingsTable, KYCTable, UserProfileTable

from app.utils.cloudinary_storage import CloudinaryStorage



ALLOWED_TYPES = ["image/*", "image/jpeg", "image/jpg", "image/png", "image/webp"]
MAX_SIZE = 5 * 1024 * 1024  # 5MB


class UserServices:
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    @staticmethod
    def _format_date_of_birth(value):
        if value is None:
            return None
        
        if isinstance(value, datetime):
            return value.date().isoformat()
        
        if isinstance(value, date):
            return value.isoformat()
        
        return str(value).split("T", 1)[0].split(" ", 1)[0]

    # Get User Profile
    def get_profile(self):
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user

            settings: SettingsTable = user.settings
            user_profile: UserProfileTable = user.user_profile
            user_kyc: KYCTable = user.user_kyc

            settings = SettingsUserResponse.model_validate(user.settings)
            profile = UserProfileResponse.model_validate(user.user_profile)

            profile_data = {
                **AccountProfileResponse.model_validate(
                    user,
                    from_attributes=True
                ).model_dump(),

                **UserProfileResponse.model_validate(
                    user.user_profile
                ).model_dump()
            }

            return GlobalResponse(
                success=True,
                message="Profile fetched successfully",
                data={
                    "profile": profile_data,
                    "settings": settings,
                    "kyc_status": user_kyc.kyc_status if user_kyc else "undefined",
                    "date_of_birth": user_kyc.date_of_birth if user_kyc else "undefined",
                    "user_gender": user_kyc.user_gender if user_kyc else "undefined",
                }
            )
        
        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception(e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    # Update User Profile
    def update_profile(
        self,
        full_name: Optional[str] = None,
        profile_picture: Optional[UploadFile] = None,
        gender: Optional[str] = None,
        date_of_birth: Optional[date] = None,
        address: Optional[str] = None,
    ) -> GlobalResponse:
        try:
            authenticated_user: AccountTable = getattr(self.request.state, "user", None)
            if authenticated_user is None:
                raise HTTPException(status_code=404, detail="User not found")

            # The auth middleware loads request.state.user using its own session.
            # Re-load the account here so every mutation is tracked by self.db,
            # the session committed at the end of this method.
            user = self.db.query(AccountTable).filter(
                AccountTable.account_id == authenticated_user.account_id
            ).one_or_none()

            if user is None:
                raise HTTPException(status_code=404, detail="User not found")

            user_profile: UserProfileTable = user.user_profile
            user_kyc: KYCTable = user.user_kyc

            if user_profile is None:
                raise HTTPException(status_code=404, detail="User profile not found")

            if full_name is not None:
                user_profile.full_name = full_name

            if address is not None:
                user_profile.address = address

            if user_kyc:
                if gender is not None:
                    normalized_gender = gender.strip().lower()

                    if normalized_gender not in ["male", "female", "other", "undefined"]:
                        raise HTTPException(status_code=400, detail="Invalid gender value")
                    
                    user_kyc.user_gender = normalized_gender

                if date_of_birth is not None:
                    user_kyc.date_of_birth = date_of_birth
            
            if profile_picture is not None:
                app_logger.info(
                    f"profile photo received filename={profile_picture.filename}, content_type={profile_picture.content_type}"
                )

                if profile_picture.content_type and profile_picture.content_type not in ALLOWED_TYPES:
                    raise HTTPException(
                        status_code=400,
                        detail="Only JPG, PNG, WEBP images allowed"
                    )

                profile_picture.file.seek(0, 2)
                size = profile_picture.file.tell()
                profile_picture.file.seek(0)

                if size > MAX_SIZE:
                    raise HTTPException(
                        status_code=400,
                        detail="Image size must be under 5MB"
                    )

                try:
                    cloudinaryStorage = CloudinaryStorage(db=self.db)

                    upload_result = cloudinaryStorage.upload_file(
                        file_path=profile_picture.file,
                        public_id=f"{user.account_id}/profile_picture",
                        file_type="image"
                    )
                    uploaded_url = upload_result.get("secure_url") or upload_result.get("url")
                    app_logger.debug(
                        f"cloudinary upload success secure_url={uploaded_url}"
                    )
                    
                except Exception as upload_error:
                    app_logger.exception(upload_error)
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=String.SERVER_ERROR
                    )

                user_profile.profile_image_url = upload_result.get("secure_url") or upload_result.get("url")

                if not user_profile.profile_image_url:
                    raise HTTPException(
                        status_code=502,
                        detail="Cloudinary upload failed: image URL missing"
                    )
            else:
                app_logger.warning(
                    f"no profile photo received. Use one file key: profile_photo/avatar/photo/file/profile_picture"
                )

            self.db.commit()
            self.db.refresh(user_profile)

            return GlobalResponse(
                success=True,
                message="Profile updated successfully",
                data={
                    "profile_picture": user_profile.profile_image_url
                }
            )
        
        except HTTPException:
            self.db.rollback()
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception(e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )
    
    def update_settings(
        self,
        payload: SettingsUserUpdateRequest
    ) -> GlobalResponse:
        try:
            authenticated_user: AccountTable = getattr(self.request.state, "user", None)
            if authenticated_user is None:
                raise HTTPException(status_code=404, detail="User not found")

            # The auth middleware loads request.state.user with a different
            # session. Re-load it here so this method mutates the same session
            # that it commits.
            user = self.db.query(AccountTable).filter(
                AccountTable.account_id == authenticated_user.account_id
            ).one_or_none()

            if user is None:
                raise HTTPException(status_code=404, detail="User not found")

            settings: SettingsTable = user.settings
            if settings is None:
                settings = SettingsTable(account_id=user.account_id)
                self.db.add(settings)

            # Nulls are treated as omitted because every preference column is non-nullable.
            changes = payload.model_dump(exclude_unset=True, exclude_none=True)
            if not changes:
                raise HTTPException(status_code=400, detail="At least one setting must be provided")

            if "language" in changes:
                language = changes["language"].strip()
                if not language or len(language) > 10:
                    raise HTTPException(status_code=422, detail="Language must be 1 to 10 characters")
                changes["language"] = language

            for field, value in changes.items():
                setattr(settings, field, value)

            self.db.commit()
            # Re-query after commit so this also works when the user's settings
            # relationship was empty and a new row was added in this request.
            settings = self.db.query(SettingsTable).filter(
                SettingsTable.account_id == user.account_id
            ).one()

            return GlobalResponse(
                success=True,
                message="Settings updated successfully",
                data={
                    "settings": SettingsUserResponse.model_validate(settings).model_dump(mode="json")
                },
            )
        
        except HTTPException:
            self.db.rollback()
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("User settings update failed: %s", e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR,
            )

    def kyc_submit(
        self,
        document_type: str,
        date_of_birth: date,
        user_gender: str,
        document_number: str,
        front_image: UploadFile,
        back_image: UploadFile,
        user_face_image: UploadFile
    ):
        try:
            try:
                birth_datetime = datetime.combine(date.fromisoformat(str(date_of_birth)), time.min)
                normalized_document_type = str(document_type).strip().lower()
                document_aliases = {
                    "national id (nid)": DocumentType.NATIONAL_ID,
                    "national id": DocumentType.NATIONAL_ID,
                    "nid": DocumentType.NATIONAL_ID,
                    "passport": DocumentType.PASSPORT,
                    "driving license": DocumentType.DRIVING_LICENSE,
                    "driving_license": DocumentType.DRIVING_LICENSE,
                    "birth certificate": DocumentType.BIRTH_CERTIFICATE,
                    "birth_certificate": DocumentType.BIRTH_CERTIFICATE,
                }
                document_enum = document_aliases.get(normalized_document_type)
                if document_enum is None:
                    document_enum = DocumentType(normalized_document_type)
                gender_enum = Gender(str(user_gender).strip().lower())

            except (ValueError, TypeError):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid date of birth, document type, or gender"
                )

            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user

            settings: SettingsTable = user.settings
            user_profile: UserProfileTable = user.user_profile
            user_kyc: KYCTable = user.user_kyc
            
            cloudinaryStorage = CloudinaryStorage(db=self.db)

            # Validate file size (5MB limit)
            MAX_SIZE = 5 * 1024 * 1024  # 5MB
            size = 0

            url_results = []
            
            for file in [front_image, back_image, user_face_image]:
                if file.content_type and not file.content_type.startswith("image/"):
                    raise HTTPException(
                        status_code=400,
                        detail="Only image files allowed"
                    )

                # move cursor to end
                file.file.seek(0, 2)
                # get size
                size = file.file.tell()
                # reset cursor
                file.file.seek(0)

                if size > MAX_SIZE:
                    raise HTTPException(
                        status_code=400,
                        detail="Image size must be under 5MB"
                    )
                
                image_url = cloudinaryStorage.upload_file(
                    file_path=file.file,
                    public_id=f"{file.filename}",
                    file_type="image"
                )

                url_results.append(image_url["url"])


            old_kyc: KYCTable = self.db.query(KYCTable).filter(
                KYCTable.account_id == user.account_id
            ).first()

            if (old_kyc and old_kyc.kyc_status == KYCStatus.VERIFIED.value):
                raise HTTPException(
                    status_code=400,
                    detail="KYC already verified. If you want to update your KYC, please contact support."
                )
            
            elif (old_kyc and old_kyc.kyc_status == KYCStatus.PENDING.value):
                raise HTTPException(
                    status_code=400,
                    detail="KYC already pending. We are reviewing your documents and will update your KYC status accordingly."
                )
            
            elif (old_kyc and old_kyc.kyc_status == KYCStatus.REJECTED.value):
                # update kyc info
                old_kyc.document_type = document_enum
                old_kyc.document_number = document_number
                old_kyc.user_gender = gender_enum
                old_kyc.date_of_birth = birth_datetime
                old_kyc.front_image_url = url_results[0]
                old_kyc.back_image_url = url_results[1]
                old_kyc.user_face_image_url = url_results[2]
                old_kyc.kyc_status = KYCStatus.PENDING.value
                old_kyc.updated_at = datetime.utcnow()

                self.db.commit()
                self.db.refresh(old_kyc)

            else:
                new_kyc: KYCTable = KYCTable(
                    account_id=user.account_id,
                    document_type=document_enum,
                    document_number=document_number,
                    front_image_url=url_results[0],
                    back_image_url=url_results[1],
                    user_face_image_url=url_results[2],
                    user_gender=gender_enum,
                    date_of_birth=birth_datetime
                )
                self.db.add(new_kyc)
                self.db.commit()
                self.db.refresh(new_kyc)

            return GlobalResponse(
                success=True,
                message="KYC documents resubmitted successfully. Your KYC status is now pending. We will review your documents and update your KYC status accordingly.",
                data={
                    "kyc_status": "pending"
                }
            )
            
        except HTTPException:
            raise
            
        except Exception as e:
            app_logger.exception(e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )



