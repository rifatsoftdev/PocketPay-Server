from fastapi import HTTPException, BackgroundTasks, Request, status
from sqlalchemy.orm import Session
from datetime import timedelta

from app.core.logger import app_logger

from app.constants import ENV, String
from app.enums import TwoFactorType
from app.models import BackupTwoFactorTable, AccountTable
from app.schema import (
    GlobalResponse, TOTPSetupRequest, TOTPConfirmRequest, TOTPAuthDisableRequest,
    EmailTFAConfirmRequest, EmailTFADisableRequest
)
from app.services.auth.token_service import TokenGenerators
from app.utils import Generators, Hashing, Helpers, TwoFactorAuth


class TFAServices(TokenGenerators):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    def __get_method(self, user_id: str, method_type: TwoFactorType) -> BackupTwoFactorTable | None:
        return self.db.query(BackupTwoFactorTable).filter(
            BackupTwoFactorTable.account_id == user_id,
            BackupTwoFactorTable.method_type == method_type
        ).first()

    def __has_enabled_method(self, user_id: str) -> bool:
        return self.db.query(BackupTwoFactorTable).filter(
            BackupTwoFactorTable.user_id == user_id,
            BackupTwoFactorTable.is_enabled == True
        ).first() is not None

    def __upsert_method(
        self,
        user_id: str,
        method_type: TwoFactorType,
        is_enabled: bool,
        delivery_address: str = None,
        secret_key: str = None
    ) -> BackupTwoFactorTable:
        method = self.__get_method(user_id, method_type)
        if not method:
            method = BackupTwoFactorTable(
                user_id=user_id,
                method_type=method_type
            )
            self.db.add(method)
            self.db.flush()

        should_be_primary = is_enabled and not self.__has_enabled_method(user_id)
        method.is_enabled = is_enabled
        method.delivery_address = delivery_address
        method.secret_key = secret_key
        method.is_primary = should_be_primary
        return method


    # ==============================================================================

    def totp_setup(self, payload: TOTPSetupRequest) -> GlobalResponse:
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user

            existing_totp: BackupTwoFactorTable = self.__get_method(user.account_id, TwoFactorType.TOTP)

            if existing_totp and existing_totp.is_enabled:
                raise HTTPException(status_code=400, detail="Two Factor Authentication already enabled")

            secret = TwoFactorAuth.generate_secret()

            method = self.__upsert_method(
                user_id=user.account_id,
                method_type=TwoFactorType.TOTP,
                is_enabled=False,
                secret_key=secret
            )

            qr_uri = TwoFactorAuth.get_qr_uri(
                user_email=user.email_address,
                issuer="PocketPay",
                secret=secret
            )

            self.db.commit()
            self.db.refresh(method)
            app_logger.info("TOTP setup created: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="TOTP secret generated",
                data={
                    "totp_secret": secret,
                    "qr_uri": qr_uri
                }
            )

        except HTTPException:
            self.db.rollback()
            raise

        except Exception:
            self.db.rollback()
            app_logger.exception("TOTP setup failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def totp_confirm(self, payload: TOTPConfirmRequest) -> GlobalResponse:
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user

            method = self.__get_method(user.account_id, TwoFactorType.TOTP)
            stored_secret = method.secret_key if method else None

            if not stored_secret:
                raise HTTPException(status_code=400, detail="TOTP secret not found")

            if not TwoFactorAuth.verify_otp(stored_secret, payload.totp_code):
                raise HTTPException(status_code=400, detail="Invalid TOTP code")

            should_be_primary = not self.__has_enabled_method(user.account_id)
            method.is_enabled = True
            method.delivery_address = None
            method.is_primary = should_be_primary

            self.db.commit()
            self.db.refresh(method)
            app_logger.info("TOTP enabled: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="Two Factor Authentication enabled",
                data={}
            )

        except HTTPException:
            self.db.rollback()
            raise

        except Exception:
            self.db.rollback()
            app_logger.exception("TOTP confirmation failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def totp_disable(self, payload: TOTPAuthDisableRequest) -> GlobalResponse:
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user

            method = self.__get_method(user.account_id, TwoFactorType.TOTP)
            if not method or not method.is_enabled:
                raise HTTPException(status_code=400, detail="TOTP secret not found")

            self.db.delete(method)

            self.db.commit()
            app_logger.info("TOTP disabled: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="Two Factor Authentication disabled",
                data={}
            )

        except HTTPException:
            self.db.rollback()
            raise

        except Exception:
            self.db.rollback()
            app_logger.exception("TOTP disable failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )


    # ==============================================================================

    def email_setup(self) -> GlobalResponse:
        pass

    def email_confirm(self, payload: EmailTFAConfirmRequest) -> GlobalResponse:
        pass

    def email_disable(self, payload: EmailTFADisableRequest) -> GlobalResponse:
        pass


    # ==============================================================================

    def sms_setup(self):
        pass
    
    def sms_confirm(self):
        pass

    def sms_disable(self):
        pass


