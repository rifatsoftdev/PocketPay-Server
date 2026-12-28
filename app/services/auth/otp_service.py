from fastapi import HTTPException, Request, BackgroundTasks
from sqlalchemy.orm import Session
from datetime import timedelta

from app.core.logger import app_logger
from app.constants import ENV, AnsiColor, String
from app.enums import OTPMethod, OTPPurpose, TwoFactorType
from app.models import SessionTable, BackupTwoFactorTable, AccountTable
from app.schema import OTPRequest, GlobalResponse, VerifyOTPRequest
from app.utils import Generators, Hashing, Helpers, TwoFactorAuth
from app.core.redis.redis_manager import redis_manager
from app.services.auth.auth_settings import require_login_enabled
from app.services.notification.notification_services import NotificationData, NotificationServices, NotificationEvent
import uuid


class OTPService():
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    @staticmethod
    def _enum_value(value) -> str:
        return value.value if hasattr(value, "value") else str(value)

    def _get_otp_user(self, user_id: str) -> AccountTable:
        user = self.db.query(AccountTable).filter(AccountTable.account_id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail=String.USER_NOT_FOUND)
        return user

    def _get_otp_delivery_address(self, user: AccountTable, method: str) -> str:
        if method == OTPMethod.EMAIL.value:
            tfa_method = self.db.query(BackupTwoFactorTable).filter(
                BackupTwoFactorTable.user_id == user.user_id,
                BackupTwoFactorTable.method_type == TwoFactorType.EMAIL,
                BackupTwoFactorTable.is_enabled == True
            ).first()
            if not tfa_method:
                raise HTTPException(status_code=400, detail="Email two-factor method is not enabled")
            return tfa_method.delivery_address or user.email_address

        if method == OTPMethod.SMS.value:
            tfa_method = self.db.query(BackupTwoFactorTable).filter(
                BackupTwoFactorTable.user_id == user.user_id,
                BackupTwoFactorTable.method_type == TwoFactorType.SMS,
                BackupTwoFactorTable.is_enabled == True
            ).first()
            if not tfa_method:
                raise HTTPException(status_code=400, detail="SMS two-factor method is not enabled")
            phone_number = tfa_method.delivery_address or f"{user.country_code or ''}{user.phone_number or ''}"
            return phone_number or None

        raise HTTPException(status_code=400, detail="OTP can only be sent by email or sms")

    def _verify_totp(self, user: AccountTable, otp: str) -> None:
        tfa_method = self.db.query(BackupTwoFactorTable).filter(
            BackupTwoFactorTable.account_id == user.account_id,
            BackupTwoFactorTable.method_type == TwoFactorType.TOTP
        ).first()

        if not tfa_method or not tfa_method.secret_key:
            raise HTTPException(status_code=400, detail="TOTP two-factor method is not enabled")

        if not TwoFactorAuth.verify_otp(tfa_method.secret_key, otp):
            raise HTTPException(status_code=401, detail=String.INVALID_OTP)

    def _validate_otp_request(
        self,
        token_payload: dict,
        method: str,
        purpose: str,
        device_id: str,
        device_uuid: str
    ) -> None:
        token_device_id = token_payload.get("device_id") or token_payload.get("android_id")
        token_device_uuid = token_payload.get("device_uuid") or token_payload.get("android_uuid")

        if device_id != token_device_id or device_uuid != token_device_uuid:
            raise HTTPException(status_code=401, detail="Invalid Device")

        if purpose != OTPPurpose.LOGIN.value:
            raise HTTPException(status_code=400, detail="Invalid OTP purpose")

    def send_otp(
        self,
        payload: OTPRequest
    ) -> GlobalResponse:
        try:
            method = self._enum_value(payload.method)
            purpose = self._enum_value(payload.purpose)
            if purpose == OTPPurpose.LOGIN.value:
                require_login_enabled(self.db)
            otp_token = payload.otp_token

            token_payload = self._decode_otp_request_token(otp_token)
            self._validate_otp_request(token_payload, method, purpose, device_id, device_uuid)

            user = self._get_otp_user(token_payload.get("user_id"))
            delever_to = self._get_otp_delivery_address(user, method)

            if not delever_to:
                raise HTTPException(status_code=400, detail="OTP delivery address not found")

            # check otp record
            otp_record = self.db.query(BackupTwoFactorTable).filter(
                BackupTwoFactorTable.otp_token == otp_token
            ).first()

            # delete old otp if exist
            if otp_record:
                self.db.delete(otp_record)
                self.db.flush()

            # genaret OTP
            make_otp = Generators.generate_otp()
            otp_hash = Hashing.create_hash(make_otp)

            # insert otp data
            otp_record = BackupTwoFactorTable(
                user_id=user.user_id,
                otp_token=otp_token,
                device_id=device_id,
                device_uuid=device_uuid,
                delever_to=delever_to,
                otp_hash=otp_hash,
                expires_at=Helpers.utc6dhaka() + timedelta(minutes=5)
            )
            self.db.add(otp_record)

            # send OTP on user
            notification_options = {
                "account_id": user.account_id,
                "notification_event": NotificationEvent.VERIFICATION_OTP,
                "template_context": {
                    "name": user.user_profile.full_name if user.user_profile else "PocketPay user",
                    "otp": make_otp,
                    "expires_in": 5,
                },
            }
            if method == OTPMethod.EMAIL.value:
                notification_options["email_address"] = delever_to
                notification_options["send_email"] = True
            elif method == OTPMethod.SMS.value:
                notification_options["phone_number"] = delever_to
                notification_options["send_sms"] = True

            queued = NotificationServices(
                self.db,
                self.background_tasks,
            ).send_notification(NotificationData(**notification_options))
            if not queued:
                raise HTTPException(status_code=500, detail="Failed to send OTP")

            self.db.commit()
            self.db.refresh(otp_record)
            app_logger.info("OTP issued: account_id=%s method=%s purpose=%s", otp_record.user_id, method, purpose)

            return GlobalResponse(
                success=True,
                message="OTP resent successfully",
                data={
                    "otp_token": otp_token,
                    "method": method,
                    "purpose": purpose
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("OTP send operation failed")
            raise HTTPException(status_code=500, detail="Internal server error")

    async def verify_otp(
        self,
        payload: VerifyOTPRequest
    ) -> GlobalResponse:
        try:
            method: str = self._enum_value(payload.method)
            purpose: str = self._enum_value(payload.purpose)
            if purpose == OTPPurpose.LOGIN.value:
                require_login_enabled(self.db)
            otp: str = payload.otp
            otp_token: str = payload.otp_token
            device_id: str = payload.device_id
            device_uuid: str = payload.device_uuid

            ip: str = self.request.client.host

            token_payload = self._decode_otp_request_token(otp_token)
            self._validate_otp_request(token_payload, method, purpose, device_id, device_uuid)
            user = self._get_otp_user(token_payload.get("user_id"))

            if purpose == OTPPurpose.LOGIN.value:
                if method != OTPMethod.EMAIL.value:
                    raise HTTPException(status_code=400, detail="Login OTP must be verified by email")

                otp_key = f"login_otp:{token_payload.get('nonce')}"
                otp_hash = await redis_manager.get(otp_key)
                if not otp_hash:
                    raise HTTPException(status_code=401, detail=String.TIME_LIMET_EXPAIRE)
                if not Hashing.verify_otp(otp, otp_hash):
                    raise HTTPException(status_code=401, detail=String.INVALID_OTP)

                session_id = Generators.generate_session_id()
                token_data = {
                    "user_id": user.account_id,
                    "account_id": user.account_id,
                    "session_id": session_id,
                    "email_address": user.email_address,
                    "device_uuid": device_uuid,
                }
                access_token = self._create_token(
                    data=token_data,
                    token_type="access",
                    expire_min=ENV.ACCESS_EXPIRE
                )
                refresh_token = self._create_token(
                    data=token_data,
                    token_type="refresh",
                    expire_day=ENV.REFRESH_EXPIRE
                )

                session = SessionTable(
                    session_id=session_id,
                    account_id=user.account_id,
                    fcm_token=None,
                    device_uuid=device_uuid,
                    device_name=token_payload.get("device_name"),
                    device_type=token_payload.get("device_type"),
                    platform=token_payload.get("platform"),
                    last_ip_address=ip,
                    is_login=True,
                    otp_verified=True,
                    login_at=Helpers.utc6dhaka(),
                    last_seen_at=Helpers.utc6dhaka(),
                )
                self.db.add(session)
                self.db.commit()
                await redis_manager.delete(otp_key)
                app_logger.info("Login OTP verified: account_id=%s", user.account_id)

                return GlobalResponse(
                    success=True,
                    message="OTP verified successfully",
                    data={
                        "user_id": user.account_id,
                        "access_token": access_token,
                        "refresh_token": refresh_token,
                        "token_type": "bearer",
                        "expires_in": ENV.ACCESS_EXPIRE,
                        "email_address": user.email_address,
                        "phone_number": f"{user.country_code or ''}{user.phone_number or ''}",
                    }
                )

            if method == OTPMethod.TOTP.value:
                self._verify_totp(user, otp)
            else:
                otp_record = self.db.query(BackupTwoFactorTable).filter(
                    BackupTwoFactorTable.otp_token == otp_token
                ).first()

                if not otp_record:
                    raise HTTPException(status_code=404, detail=String.OTP_NOT_FOUND)

                if otp_record.expires_at and otp_record.expires_at < Helpers.utc6dhaka():
                    self.db.delete(otp_record)
                    self.db.commit()
                    raise HTTPException(status_code=401, detail=String.TIME_LIMET_EXPAIRE)

                if not Hashing.verify_otp(otp, otp_record.otp_hash):
                    raise HTTPException(status_code=401, detail=String.INVALID_OTP)

                expected_delivery_address = self._get_otp_delivery_address(user, method)
                if otp_record.delever_to != expected_delivery_address:
                    raise HTTPException(status_code=400, detail="Invalid OTP method")

                self.db.delete(otp_record)

                if not user.email_verified and method == OTPMethod.EMAIL.value:
                    user.email_verified = True

                if not user.phone_verified and method == OTPMethod.SMS.value:
                    user.phone_verified = True

                self.db.commit()

            access_token = self._create_token(
                data={
                    "user_id": user.user_id,
                    "email_address": user.email_address,
                    "device_id": device_id,
                    "device_uuid": device_uuid
                },
                token_type="access",
                expire_min=ENV.ACCESS_EXPIRE
            )

            refresh_token = self._create_token(
                data={
                    "user_id": user.user_id,
                    "email_address": user.email_address,
                    "device_id": device_id,
                    "device_uuid": device_uuid
                },
                token_type="refresh",
                expire_min=ENV.REFRESH_EXPIRE
            )

            session = self.db.query(SessionTable).filter(
                SessionTable.user_id == user.user_id,
                SessionTable.device_id == device_id,
                SessionTable.device_uuid == device_uuid,
                SessionTable.refresh_token_hash == None,
                SessionTable.is_login == False
            ).first()

            if session:
                session.access_token_hash = Hashing.create_hash(access_token)
                session.refresh_token_hash = Hashing.create_hash(refresh_token)
                session.last_ip_address = ip
                session.is_login = True
                session.otp_verified = True
                session.login_at = Helpers.utc6dhaka()
                self.db.commit()
                self.db.refresh(session)
            else:
                session = SessionTable(
                    user_id=user.user_id,
                    fcm_token=None,
                    access_token_hash=Hashing.create_hash(access_token),
                    refresh_token_hash=Hashing.create_hash(refresh_token),
                    device_uuid=device_uuid,
                    device_id=device_id,
                    last_ip_address=ip,
                    is_login=True,
                    otp_verified=True,
                )
                self.db.add(session)
                self.db.commit()
                self.db.refresh(session)

            app_logger.info("OTP verified and session activated: account_id=%s method=%s", user.user_id, method)
            return GlobalResponse(
                success=True,
                message="OTP verified successfully",
                data={
                    "user_id": user.user_id,
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "token_type": "bearer",
                    "expires_in": ENV.ACCESS_EXPIRE,
                    "email_address": user.email_address,
                    "phone_number": user.country_code + user.phone_number
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("OTP verification failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    
