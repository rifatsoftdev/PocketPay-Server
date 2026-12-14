from pydantic import BaseModel
from typing import Optional



# Global response
class GlobalResponse(BaseModel):
    success: bool
    message: str
    data: dict
    next_step: Optional[dict] = None
    pagination: Optional[dict] = None
