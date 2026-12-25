from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.core.logger import app_logger
from datetime import datetime, timedelta

from app.models import SessionTable


class SessionService:

    # --------------------------------------------------
    # 1️⃣ Check login (API guard)
    # --------------------------------------------------
    @staticmethod
    def check_login(
        db: Session,
        user_id: str,
        android_id: str,
        uuid: str
    ) -> bool:
        try:
            session = db.query(SessionTable).filter(
                SessionTable.user_id == user_id,
                SessionTable.device_id == android_id,
                SessionTable.device_uuid == uuid,
                SessionTable.is_login == True
            ).first()

            is_logged_in = session is not None
            app_logger.debug("Session login check completed: user_id=%s active=%s", user_id, is_logged_in)
            return is_logged_in

        except SQLAlchemyError as e:
            app_logger.exception("Session login check failed")
            return False


    # --------------------------------------------------
    # 3️⃣ Logout (normal logout)
    # --------------------------------------------------
    @staticmethod
    def perform_logout(
        db: Session,
        user_id: str,
        android_id: str,
        uuid: str
    ) -> bool:
        try:
            session = db.query(SessionTable).filter(
                SessionTable.user_id == user_id,
                SessionTable.device_id == android_id,
                SessionTable.device_uuid == uuid,
                SessionTable.is_login == True
            ).first()

            if not session:
                return False

            session.is_login = False
            session.logout_at = datetime.utcnow()

            db.commit()
            app_logger.info("Session logout completed: user_id=%s", user_id)
            return True

        except SQLAlchemyError as e:
            db.rollback()
            app_logger.exception("Session logout failed")
            return False


    # --------------------------------------------------
    # 4️⃣ Get active session (READ ONLY)
    # --------------------------------------------------
    @staticmethod
    def get_active_session(
        db: Session,
        user_id: str,
        android_id: str,
        uuid: str
    ) -> SessionTable | None:
        try:
            session = db.query(SessionTable).filter(
                SessionTable.user_id == user_id,
                SessionTable.device_id == android_id,
                SessionTable.device_uuid == uuid,
                SessionTable.is_login == True
            ).first()
            app_logger.debug("Active session lookup completed: user_id=%s found=%s", user_id, session is not None)
            return session

        except SQLAlchemyError as e:
            app_logger.exception("Active session lookup failed")
            return None


    # --------------------------------------------------
    # 6️⃣ Heartbeat / last seen update
    # --------------------------------------------------
    @staticmethod
    def update_last_seen(
        db: Session,
        user_id: str,
        android_id: str,
        uuid: str
    ) -> bool:
        try:
            session = db.query(SessionTable).filter(
                SessionTable.user_id == user_id,
                SessionTable.device_id == android_id,
                SessionTable.device_uuid == uuid,
                SessionTable.is_login == True
            ).first()

            if not session:
                return False

            session.last_seen_at = datetime.utcnow()
            db.commit()
            app_logger.debug("Session heartbeat updated: user_id=%s", user_id)
            return True

        except SQLAlchemyError as e:
            db.rollback()
            app_logger.exception("Session last-seen update failed")
            return False


    # --------------------------------------------------
    # 8️⃣ Force logout user (admin / security)
    # --------------------------------------------------
    @staticmethod
    def force_logout_user(
        db: Session,
        user_id: str
    ) -> int:
        try:
            result = db.query(SessionTable).filter(
                SessionTable.user_id == user_id,
                SessionTable.is_login == True
            ).update({
                "is_login": False,
                "logout_at": datetime.utcnow()
            })

            db.commit()
            app_logger.info("User sessions force-logged out: user_id=%s count=%s", user_id, result)
            return result

        except SQLAlchemyError as e:
            db.rollback()
            app_logger.exception("Forced user logout failed")
            return 0


    # --------------------------------------------------
    # 9️⃣ Cleanup old sessions (cron job)
    # --------------------------------------------------
    @staticmethod
    def cleanup_old_sessions(
        db: Session,
        days: int = 90
    ) -> int:
        try:
            threshold = datetime.utcnow() - timedelta(days=days)

            result = db.query(SessionTable).filter(
                SessionTable.login_at == False,
                SessionTable.logout_at < threshold
            ).delete()

            db.commit()
            app_logger.info("Old sessions cleaned up: count=%s retention_days=%s", result, days)
            return result

        except SQLAlchemyError as e:
            db.rollback()
            app_logger.exception("Old session cleanup failed")
            return 0
