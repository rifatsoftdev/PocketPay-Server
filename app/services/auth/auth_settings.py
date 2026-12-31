from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.logger import app_logger
from app.models import AppConfigTable



def require_setting_enabled(
    db: Session,
    category: str,
    setting: str,
    detail: str,
    default: bool = True,
) -> None:
    """Block an auth operation when its persisted app setting is disabled."""
    config = db.query(AppConfigTable).filter(
        AppConfigTable.key == category,
        AppConfigTable.is_active.is_(True),
    ).first()

    values = config.value if config and isinstance(config.value, dict) else {}
    enabled = values.get(setting, default)
    
    if enabled is False:
        app_logger.warning("Application feature blocked by settings: category=%s setting=%s", category, setting)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def require_login_enabled(db: Session) -> None:
    require_setting_enabled(db, "auth_settings", "login_enabled", "Login is currently disabled")


def require_registration_enabled(db: Session) -> None:
    require_setting_enabled(db, "auth_settings", "signup_enabled", "Registration is currently disabled")
    require_setting_enabled(
        db,
        "system_settings",
        "registration_enabled",
        "Registration is currently disabled",
    )


def require_password_reset_enabled(db: Session) -> None:
    require_setting_enabled(
        db,
        "auth_settings",
        "password_reset_enabled",
        "Password reset is currently disabled",
    )
