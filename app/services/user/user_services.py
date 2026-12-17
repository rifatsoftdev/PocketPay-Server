import traceback
from typing import Optional

from fastapi import HTTPException, Request, BackgroundTasks, UploadFile, status
from sqlalchemy.orm import Session
from datetime import date, datetime, time

from app.constants import AnsiColor, String, ENV
from app.enums import KYCStatus, Gender, DocumentType
from app.schema import GlobalResponse, SettingsUserResponse, UserProfileResponse, AccountProfileResponse, SessionUserResponse
from app.models import SessionTable, AccountTable, SettingsTable, KYCTable, UserProfileTable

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
                    "settings": settings
                }
            )
        
        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    # def edit_info(self):
    #     try:
    #         user_agent: str = self.request.headers.get("User-Agent")
    #         device_uuid: str = self.request.headers.get("X-Device-UUID")
    #         device_name: str = self.request.headers.get("X-Device-Name")
    #         device_type: str = self.request.headers.get("X-Device-Type")
    #         platform: str = self.request.headers.get("X-Platform")
    #         user: AccountTable = self.request.state.user

    #         return GlobalResponse(
    #             success=True,
    #             message="Profile Edit Info",
    #             data={
    #                 "profile_picture": None
    #             }
    #         )
        
    #     except HTTPException:
    #         raise

    #     except Exception as e:
    #         print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
    #         raise HTTPException(status_code=500, detail=String.SERVER_ERROR)
    
    def update_profile(
        self,
        full_name: Optional[str] = None,
        profile_photo: Optional[UploadFile] = None
    ) -> GlobalResponse:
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

            if full_name is not None:
                user_profile.full_name = full_name

            # if gender is not None:
            #     normalized_gender = gender.strip().lower()
            #     if normalized_gender not in ["male", "female", "other", "undefined"]:
            #         raise HTTPException(status_code=400, detail="Invalid gender value")
            #     user.user_gender = normalized_gender

            if profile_photo is not None:
                print(
                    f"{AnsiColor.BLUE}INFO{AnsiColor.RESET}: profile photo received "
                    f"filename={profile_photo.filename}, content_type={profile_photo.content_type}"
                )

                if profile_photo.content_type and profile_photo.content_type not in ALLOWED_TYPES:
                    raise HTTPException(
                        status_code=400,
                        detail="Only JPG, PNG, WEBP images allowed"
                    )

                profile_photo.file.seek(0, 2)
                size = profile_photo.file.tell()
                profile_photo.file.seek(0)

                if size > MAX_SIZE:
                    raise HTTPException(
                        status_code=400,
                        detail="Image size must be under 5MB"
                    )

                try:
                    cloudinaryStorage = CloudinaryStorage(db=self.db)

                    upload_result = cloudinaryStorage.upload_file(
                        file_path=profile_photo.file,
                        public_id=f"{user.user_id}/profile_photo",
                        file_type="image"
                    )
                    uploaded_url = upload_result.get("secure_url") or upload_result.get("url")
                    print(
                        f"{AnsiColor.BLUE}INFO{AnsiColor.RESET}: cloudinary upload success "
                        f"secure_url={uploaded_url}"
                    )
                except Exception as upload_error:
                    print(f"{AnsiColor.RED}ERROR{AnsiColor.RESET}: Cloudinary upload failed -> {upload_error}")
                    traceback.print_exc()
                    raise HTTPException(
                        status_code=502,
                        detail=f"Cloudinary upload failed: {str(upload_error)}"
                    )

                user_profile.profile_image_url = upload_result.get("secure_url") or upload_result.get("url")

                if not user_profile.profile_image_url:
                    raise HTTPException(status_code=502, detail="Cloudinary upload failed: image URL missing")
            else:
                print(
                    f"{AnsiColor.YELLOW}INFO{AnsiColor.RESET}: no profile photo received. "
                    "Use one file key: profile_photo/avatar/photo/file/profile_picture"
                )

            self.db.commit()
            self.db.refresh(user)

            return GlobalResponse(
                success=True,
                message="Profile updated successfully",
                data={
                    "profile_picture": user_profile.profile_image_url
                }
            )
        
        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            traceback.print_exc()
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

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
                raise HTTPException(status_code=400, detail="Invalid date of birth, document type, or gender")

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
            print(f"{AnsiColor.RED}ERROR{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)



