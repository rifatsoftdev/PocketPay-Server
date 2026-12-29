from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator



class EducationInstituteCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    institute_code: str = Field(min_length=2, max_length=50)
    institute_name: str = Field(min_length=2, max_length=200)
    institute_type: Optional[str] = Field(default=None, max_length=50)
    logo_url: Optional[str] = None
    description: str = ""
    min_amount: Optional[Decimal] = Field(default=None, ge=0)
    max_amount: Optional[Decimal] = Field(default=None, ge=0)
    meta_data: Optional[dict] = None

    @model_validator(mode="after")
    def validate_amount_bounds(self):
        if self.min_amount is not None and self.max_amount is not None and self.min_amount > self.max_amount:
            raise ValueError("min_amount cannot be greater than max_amount")
        return self


class EducationInstituteUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    institute_code: Optional[str] = Field(default=None, min_length=2, max_length=50)
    institute_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    institute_type: Optional[str] = Field(default=None, max_length=50)
    logo_url: Optional[str] = None
    description: Optional[str] = None
    min_amount: Optional[Decimal] = Field(default=None, ge=0)
    max_amount: Optional[Decimal] = Field(default=None, ge=0)
    meta_data: Optional[dict] = None


class EducationInstituteStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool


class EducationFeePaymentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_password: str
    institute_id: int = Field(gt=0)
    student_id: str = Field(min_length=1, max_length=100)
    student_name: Optional[str] = Field(default=None, max_length=200)
    fee_type: Optional[str] = Field(default=None, max_length=100)
    academic_session: Optional[str] = Field(default=None, max_length=100)
    amount: Decimal = Field(gt=0)
    reference: Optional[str] = Field(default=None, max_length=200)
