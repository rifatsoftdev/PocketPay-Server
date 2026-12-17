from pydantic import BaseModel, ConfigDict, EmailStr



# Schema for QR request
class QRRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email_address: EmailStr
