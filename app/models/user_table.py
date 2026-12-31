# PocketPay-Server/app/models/user_table.py

from sqlalchemy import Column, ForeignKey, String, DateTime, Boolean, Enum, Integer, Numeric, JSON
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import Gender, UserType, BillCategory, ActivityStatus
from app.utils import TimezoneHelpers



class AccountTable(Base):
    __tablename__ = "user_account"

    account_id = Column(
        String,
        primary_key=True,
        index=True,
    )

    email_address = Column(
        String(254),
        unique=True,
        index=True,
        nullable=False
    )
    country_code = Column(
        String(4),
        ForeignKey("country_list.country_code"),
        nullable=False
    )
    phone_number = Column(
        String(14),
        unique=True,
        index=True,
        nullable=False
    )
    password_hash = Column(
        String,
        nullable=True
    )
    link_google = Column(
        String,
        nullable=True
    )
    
    account_number = Column(
        String,
        unique=True,
        nullable=False,
        index=True
    )

    user_type = Column(
        Enum(UserType),
        default=UserType.NORMAL,
        nullable=False
    )

    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow)
    updated_at = Column(DateTime(timezone=True), onupdate=TimezoneHelpers.utcnow)

    # Relationship with UserProfileTable for one-to-one mapping between user and profile
    user_profile = relationship(
        "UserProfileTable",
        back_populates="user_account",
        foreign_keys="UserProfileTable.account_id",
        uselist=False,
        cascade="all, delete-orphan"
    )

    # Relationship with AgentProfileTable for one-to-one mapping between user and agent profile
    agent_profile = relationship(
        "AgentProfileTable",
        back_populates="user_account",
        uselist=False,
        cascade="all, delete-orphan"
    )

    # Relationship with MerchantProfileTable for one-to-one mapping between user and merchant profile
    merchant_profile = relationship(
        "MerchantProfileTable",
        back_populates="user_account",
        uselist=False,
        cascade="all, delete-orphan"
    )

    # Relationship with BillProviderProfileTable for one-to-one mapping between user and bill provider profile
    bill_provider_profile = relationship(
        "BillProviderProfileTable",
        back_populates="user_account",
        uselist=False,
        cascade="all, delete-orphan"
    )

    # Relationship with UserProfileTable for one-to-many mapping between user and referred users
    referred_users = relationship(
        "UserProfileTable",
        foreign_keys="UserProfileTable.referral_account",
        back_populates="referrer"
    )


    # KYC relationship for one-to-one mapping between user and kyc
    user_kyc = relationship(
        "KYCTable",
        back_populates="user_account",
        uselist=False,
        cascade="all, delete-orphan"
    )
    
    # Wallet relationship for one-to-one mapping between user and wallet
    wallet = relationship(
        "WalletTable",
        back_populates="user_account",
        uselist=False,
        cascade="all, delete-orphan"
    )

    cards = relationship(
        "CardTable",
        back_populates="user_account"
    )

    bank_transactions = relationship(
        "BankTransactionTable",
        back_populates="user_account"
    )

    # BackupTwoFactorTable relationship for one-to-many mapping between user and backup two-factor methods
    backup_two_factor_methods = relationship(
        "BackupTwoFactorTable",
        back_populates="user_account",
        cascade="all, delete-orphan"
    )

    # Settings relationship for one-to-one mapping between user and settings
    settings = relationship(
        "SettingsTable",
        back_populates="user_account",
        uselist=False,
        cascade="all, delete-orphan"
    )

    # Notifications relationship for one-to-many mapping between user and notifications
    notifications = relationship(
        "NotificationTable",
        foreign_keys="NotificationTable.account_id",
        back_populates="user_account",
        cascade="all, delete-orphan"
    )

    # Relationship with DevTable for one-to-many mapping between user and developer credentials
    developer_credentials = relationship(
        "DevTable",
        back_populates="user_account"
    )

    #  Relationship with SessionTable for one-to-many mapping between user and sessions
    deletion_requests = relationship(
        "DeletedUserTable",
        back_populates="account",
        passive_deletes=True
    )

    # Relationship with SessionTable for one-to-many mapping between user and sessions
    sessions = relationship(
        "SessionTable",
        back_populates="user_account",
        foreign_keys="SessionTable.account_id"
    )

    # Relationship with ResetPasswordTable for one-to-many mapping between user and password resets
    password_resets = relationship(
        "ResetPasswordTable",
        back_populates="user_account"
    )

    # Relationship with CountryTable
    country = relationship(
        "CountryTable",
        back_populates="users",
        foreign_keys=[country_code]
    )


class UserProfileTable(Base):
    __tablename__ = "user_profile"

    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        primary_key=True
    )
    
    full_name = Column(
        String(30),
        nullable=False
    )
    profile_image_url = Column(
        String,
        nullable=True
    )
    referral_account = Column(
        String,
        ForeignKey("user_account.account_id"),
        nullable=True
    )
    address = Column(
        String,
        nullable=True,
    )

    # Relationship with AccountTable for one-to-one mapping between user and account
    user_account = relationship(
        "AccountTable",
        back_populates="user_profile",
        foreign_keys=[account_id]
    )

    # Relationship with AccountTable for one-to-one mapping between user and referrer account
    referrer = relationship(
        "AccountTable",
        foreign_keys=[referral_account],
        back_populates="referred_users"
    )


class AgentProfileTable(Base):
    __tablename__ = "agent_profile"

    agent_id = Column(
        String,
        unique=True
    )

    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        primary_key=True
    )

    agent_name = Column(
        String(30),
        nullable=False
    )
    shop_name = Column(
        String(30),
        nullable=False
    )
    agent_logo_url = Column(
        String,
        nullable=True
    )
    agent_address = Column(
        String,
        nullable=True
    )
    
    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow)
    updated_at = Column(DateTime(timezone=True), onupdate=TimezoneHelpers.utcnow)

    # Relationship with AccountTable for one-to-one mapping between agent and account
    user_account = relationship(
        "AccountTable",
        back_populates="agent_profile"
    )


class MerchantProfileTable(Base):
    __tablename__ = "merchant_profile"

    merchant_id = Column(
        String,
        unique=True
    )

    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        primary_key=True
    )

    merchant_name = Column(
        String(30),
        nullable=False
    )
    merchant_logo_url = Column(
        String,
        nullable=True
    )
    merchant_address = Column(
        String,
        nullable=True
    )
    
    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow)
    updated_at = Column(DateTime(timezone=True), onupdate=TimezoneHelpers.utcnow)

    # Relationship with AccountTable for one-to-one mapping between merchant and account
    user_account = relationship(
        "AccountTable",
        back_populates="merchant_profile"
    )


class BillProviderProfileTable(Base):
    __tablename__ = "bill_providers_profile"

    biller_id = Column(
        String,
        unique=True
    )
    
    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        primary_key=True
    )

    company_name = Column(
        String(30),
        nullable=False
    )
    description = Column(
        String(255),
        nullable=False
    )
    category = Column(
        Enum(BillCategory,
        native_enum=False),
        nullable=False
    )
    company_logo = Column(
        String,
        nullable=True
    )
    

    # min_amount = Column(Numeric(18, 2), nullable=True)
    # max_amount = Column(Numeric(18, 2), nullable=True)

    meta_data = Column(JSON, nullable=True)

    status = Column(
        Enum(ActivityStatus),
        default=ActivityStatus.PENDING,
        nullable=False
    )

    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow)
    updated_at = Column(DateTime(timezone=True), onupdate=TimezoneHelpers.utcnow)

    user_account = relationship(
        "AccountTable",
        back_populates="bill_provider_profile"
    )


