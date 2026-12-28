from fastapi import HTTPException, Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.logger import app_logger
from app.models import BillProviderProfileTable
from app.schema import BillProviderProfileCreateRequest, BillProviderProfileUpdateRequest, GlobalResponse
from app.services.auth.user_verification import UserVerificationService


class BillProviderProfileService:
    def __init__(self, db: Session, request: Request):
        self.db = db
        self.request = request

    @staticmethod
    def _serialize(profile: BillProviderProfileTable) -> dict:
        return {
            "account_id": profile.account_id,
            "company_name": profile.company_name,
            "description": profile.description,
            "category": profile.category.value,
            "company_logo": profile.company_logo,
            "meta_data": profile.meta_data,
            "status": profile.status.value,
            "created_at": profile.created_at,
            "updated_at": profile.updated_at,
        }

    def create_profile(self, payload: BillProviderProfileCreateRequest) -> GlobalResponse:
        user, _ = UserVerificationService(db=self.db, request=self.request).verify_authorization()
        if self.db.query(BillProviderProfileTable).filter_by(account_id=user.account_id).first():
            raise HTTPException(status_code=409, detail="Bill provider profile already exists for this account")
        if self.db.query(BillProviderProfileTable).filter(
            BillProviderProfileTable.company_name.ilike(payload.company_name.strip())
        ).first():
            raise HTTPException(status_code=409, detail="Company name already exists")

        values = payload.model_dump()
        values["company_name"] = values["company_name"].strip()
        profile = BillProviderProfileTable(account_id=user.account_id, **values)
        try:
            self.db.add(profile)
            self.db.commit()
            self.db.refresh(profile)
            app_logger.info("Bill provider profile submitted: account_id=%s", user.account_id)
            return GlobalResponse(success=True, message="Bill provider profile submitted", data={"profile": self._serialize(profile)})
        except IntegrityError:
            self.db.rollback()
            app_logger.warning("Bill provider profile creation conflict: account_id=%s", user.account_id)
            raise HTTPException(status_code=409, detail="Bill provider profile or company name already exists")
        except Exception:
            self.db.rollback()
            app_logger.exception("Bill provider profile creation failed: account_id=%s", user.account_id)
            raise

    def get_profile(self) -> GlobalResponse:
        user, _ = UserVerificationService(db=self.db, request=self.request).verify_authorization()
        profile = self.db.query(BillProviderProfileTable).filter_by(account_id=user.account_id).first()
        if not profile:
            raise HTTPException(status_code=404, detail="Bill provider profile not found")
        app_logger.debug("Bill provider profile retrieved: account_id=%s", user.account_id)
        return GlobalResponse(success=True, message="Bill provider profile fetched", data={"profile": self._serialize(profile)})

    def update_profile(self, payload: BillProviderProfileUpdateRequest) -> GlobalResponse:
        user, _ = UserVerificationService(db=self.db, request=self.request).verify_authorization()
        profile = self.db.query(BillProviderProfileTable).filter_by(account_id=user.account_id).first()
        if not profile:
            raise HTTPException(status_code=404, detail="Bill provider profile not found")
        updates = payload.model_dump(exclude_unset=True)
        if "company_name" in updates:
            updates["company_name"] = updates["company_name"].strip()
            duplicate = self.db.query(BillProviderProfileTable).filter(
                BillProviderProfileTable.company_name.ilike(updates["company_name"]),
                BillProviderProfileTable.account_id != user.account_id,
            ).first()
            if duplicate:
                raise HTTPException(status_code=409, detail="Company name already exists")
        for field, value in updates.items():
            setattr(profile, field, value)
        try:
            self.db.commit()
            self.db.refresh(profile)
            app_logger.info("Bill provider profile updated: account_id=%s", user.account_id)
            return GlobalResponse(success=True, message="Bill provider profile updated", data={"profile": self._serialize(profile)})
        except IntegrityError:
            self.db.rollback()
            app_logger.warning("Bill provider profile update conflict: account_id=%s", user.account_id)
            raise HTTPException(status_code=409, detail="Company name already exists")
        except Exception:
            self.db.rollback()
            app_logger.exception("Bill provider profile update failed: account_id=%s", user.account_id)
            raise
