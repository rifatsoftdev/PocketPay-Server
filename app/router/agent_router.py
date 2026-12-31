from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.schema import (
    AgentProfileCreateRequest,
    AgentProfileUpdateRequest,
    GlobalResponse,
)
from app.services.account.agentprofile_service import AgentProfileService



agent_router = APIRouter()


# ==============================================================================

@agent_router.post(
    "/profile",
    response_model=GlobalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_agent_profile(
    payload: AgentProfileCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return AgentProfileService(
        db=db, 
        request=request
    ).create_profile(payload)




# ==============================================================================

@agent_router.get("/profile", response_model=GlobalResponse)
def get_agent_profile(
    request: Request,
    db: Session = Depends(get_db),
):
    return AgentProfileService(
        db=db, 
        request=request
    ).get_profile()




# ==============================================================================

@agent_router.patch("/profile", response_model=GlobalResponse)
def update_agent_profile(
    payload: AgentProfileUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return AgentProfileService(
        db=db, 
        request=request
    ).update_profile(payload)




# ==============================================================================
