from fastapi import HTTPException, Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.logger import app_logger
from app.models import MerchantProfileTable
from app.schema import MerchantProfileCreateRequest, MerchantProfileUpdateRequest, GlobalResponse
from app.services.auth.user_verification import UserVerificationService


class MerchantProfileService:
    def __init__(self, db: Session, request: Request):
        self.db = db
        self.request = request

    @staticmethod
    def _serialize(profile: MerchantProfileTable) -> dict:
        return {
            "account_id": profile.account_id,
            "merchant_name": profile.merchant_name,
            "merchant_logo_url": profile.merchant_logo_url,
            "merchant_address": profile.merchant_address,
            "created_at": profile.created_at,
            "updated_at": profile.updated_at,
        }

    def create_profile(self, payload: MerchantProfileCreateRequest) -> GlobalResponse:
        user, _ = UserVerificationService(db=self.db, request=self.request).verify_authorization()
        if self.db.query(MerchantProfileTable).filter_by(account_id=user.account_id).first():
            raise HTTPException(status_code=409, detail="Merchant profile already exists for this account")
        profile = MerchantProfileTable(account_id=user.account_id, **payload.model_dump())
        try:
            self.db.add(profile)
            self.db.commit()
            self.db.refresh(profile)
            app_logger.info("Merchant profile created: account_id=%s", user.account_id)
            return GlobalResponse(success=True, message="Merchant profile created", data={"profile": self._serialize(profile)})
        except IntegrityError:
            self.db.rollback()
            app_logger.warning("Merchant profile creation conflict: account_id=%s", user.account_id)
            raise HTTPException(status_code=409, detail="Merchant profile already exists for this account")
        except Exception:
            self.db.rollback()
            app_logger.exception("Merchant profile creation failed: account_id=%s", user.account_id)
            raise

    def get_profile(self) -> GlobalResponse:
        user, _ = UserVerificationService(db=self.db, request=self.request).verify_authorization()
        profile = self.db.query(MerchantProfileTable).filter_by(account_id=user.account_id).first()
        if not profile:
            raise HTTPException(status_code=404, detail="Merchant profile not found")
        app_logger.debug("Merchant profile retrieved: account_id=%s", user.account_id)
        return GlobalResponse(success=True, message="Merchant profile fetched", data={"profile": self._serialize(profile)})

    def update_profile(self, payload: MerchantProfileUpdateRequest) -> GlobalResponse:
        user, _ = UserVerificationService(db=self.db, request=self.request).verify_authorization()
        profile = self.db.query(MerchantProfileTable).filter_by(account_id=user.account_id).first()
        if not profile:
            raise HTTPException(status_code=404, detail="Merchant profile not found")
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(profile, field, value)
        self.db.commit()
        self.db.refresh(profile)
        app_logger.info("Merchant profile updated: account_id=%s", user.account_id)
        return GlobalResponse(success=True, message="Merchant profile updated", data={"profile": self._serialize(profile)})
