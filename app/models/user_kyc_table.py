# PocketPay-Server/app/models/user_kyc_table.py

from sqlalchemy import Column, String, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import KYCStatus, Gender, DocumentType
from app.utils import TimezoneHelpers



class KYCTable(Base):
    __tablename__ = "user_kyc"
    
    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        primary_key=True,
        nullable=False,
    )

    document_type = Column(
        Enum(DocumentType),
        nullable=False
    )

    document_number = Column(
        String,
        nullable=True
    )
    front_image_url = Column(
        String,
        nullable=True
    )
    back_image_url = Column(
        String,
        nullable=True
    )
    user_face_image_url = Column(
        String,
        nullable=True
    )

    user_gender = Column(
        Enum(Gender),
        default=Gender.UNDIFINED
    )
    date_of_birth = Column(
        DateTime(timezone=True),
        nullable=True
    )
    
    kyc_status = Column(
        Enum(KYCStatus),
        default=KYCStatus.PENDING
    )
    rejection_reason = Column(
        String,
        nullable=True
    )

    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow)
    updated_at = Column(DateTime(timezone=True), onupdate=TimezoneHelpers.utcnow)

    # Relationship with UserTable for one-to-one mapping between user and kyc
    user_account = relationship(
        "AccountTable",
        back_populates="user_kyc"
    )
