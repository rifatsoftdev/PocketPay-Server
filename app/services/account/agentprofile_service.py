from fastapi import HTTPException, Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.logger import app_logger
from app.models import AgentProfileTable
from app.schema import AgentProfileCreateRequest, AgentProfileUpdateRequest, GlobalResponse
from app.services.auth.user_verification import UserVerificationService


class AgentProfileService:
    def __init__(self, db: Session, request: Request):
        self.db = db
        self.request = request

    @staticmethod
    def _serialize(profile: AgentProfileTable) -> dict:
        return {
            "account_id": profile.account_id,
            "agent_name": profile.agent_name,
            "shop_name": profile.shop_name,
            "agent_logo_url": profile.agent_logo_url,
            "agent_address": profile.agent_address,
            "created_at": profile.created_at,
            "updated_at": profile.updated_at,
        }

    def create_profile(self, payload: AgentProfileCreateRequest) -> GlobalResponse:
        user, _ = UserVerificationService(db=self.db, request=self.request).verify_authorization()
        if self.db.query(AgentProfileTable).filter_by(account_id=user.account_id).first():
            raise HTTPException(status_code=409, detail="Agent profile already exists for this account")
        profile = AgentProfileTable(account_id=user.account_id, **payload.model_dump())
        try:
            self.db.add(profile)
            self.db.commit()
            self.db.refresh(profile)
            app_logger.info("Agent profile created: account_id=%s", user.account_id)
            return GlobalResponse(success=True, message="Agent profile created", data={"profile": self._serialize(profile)})
        except IntegrityError:
            self.db.rollback()
            app_logger.warning("Agent profile creation conflict: account_id=%s", user.account_id)
            raise HTTPException(status_code=409, detail="Agent profile already exists for this account")
        except Exception:
            self.db.rollback()
            app_logger.exception("Agent profile creation failed: account_id=%s", user.account_id)
            raise

    def get_profile(self) -> GlobalResponse:
        user, _ = UserVerificationService(db=self.db, request=self.request).verify_authorization()
        profile = self.db.query(AgentProfileTable).filter_by(account_id=user.account_id).first()
        if not profile:
            raise HTTPException(status_code=404, detail="Agent profile not found")
        app_logger.debug("Agent profile retrieved: account_id=%s", user.account_id)
        return GlobalResponse(success=True, message="Agent profile fetched", data={"profile": self._serialize(profile)})

    def update_profile(self, payload: AgentProfileUpdateRequest) -> GlobalResponse:
        user, _ = UserVerificationService(db=self.db, request=self.request).verify_authorization()
        profile = self.db.query(AgentProfileTable).filter_by(account_id=user.account_id).first()
        if not profile:
            raise HTTPException(status_code=404, detail="Agent profile not found")
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(profile, field, value)
        self.db.commit()
        self.db.refresh(profile)
        app_logger.info("Agent profile updated: account_id=%s", user.account_id)
        return GlobalResponse(success=True, message="Agent profile updated", data={"profile": self._serialize(profile)})
