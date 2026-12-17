from decimal import Decimal
from uuid import uuid4
from datetime import datetime, timezone

from fastapi import BackgroundTasks, HTTPException, Request
from sqlalchemy.orm import Session

from app.constants import AnsiColor, String
from app.enums import NotificationType, ActivityStatus, TransactionType, TransactionMethod, FeeType, FeePayer, FeeCalculationType
from app.models import TransactionFeeTable, SettingsTable, AdminTable, CountryTable, AccountTable, WalletTable, AppConfigTable
from app.schema import GlobalResponse, CancelDeleteAccountRequest
from app.utils import Generators, Hashing

from app.models.admin_table import AdminRole
from app.services.auth.user_repository import UserRepository


DEFAULT_TRANSACTION_FEES = [
    # DEPOSIT
    {
        "transaction_type": TransactionType.DEPOSIT,
        "transaction_method": TransactionMethod.INTERNAL,
        "fee_type": FeeType.DEPOSIT_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("0"),
        "fee_payer": FeePayer.PLATFORM,
    },
    {
        "transaction_type": TransactionType.DEPOSIT,
        "transaction_method": TransactionMethod.BANK,
        "fee_type": FeeType.DEPOSIT_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("0"),
        "fee_payer": FeePayer.PLATFORM,
    },
    {
        "transaction_type": TransactionType.DEPOSIT,
        "transaction_method": TransactionMethod.MFS,
        "fee_type": FeeType.DEPOSIT_FEE,
        "calculation_type": FeeCalculationType.PERCENTAGE,
        "fee_value": Decimal("1.00"),
        "minimum_fee": Decimal("5"),
        "maximum_fee": Decimal("50"),
        "fee_payer": FeePayer.SENDER,
    },

    # WITHDRAW
    {
        "transaction_type": TransactionType.WITHDRAW,
        "transaction_method": TransactionMethod.INTERNAL,
        "fee_type": FeeType.WITHDRAWAL_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("0"),
        "fee_payer": FeePayer.PLATFORM,
    },
    {
        "transaction_type": TransactionType.WITHDRAW,
        "transaction_method": TransactionMethod.AGENT,
        "fee_type": FeeType.WITHDRAWAL_FEE,
        "calculation_type": FeeCalculationType.PERCENTAGE,
        "fee_value": Decimal("1.00"),
        "minimum_fee": Decimal("5"),
        "maximum_fee": Decimal("20"),
        "fee_payer": FeePayer.SENDER,
    },
    {
        "transaction_type": TransactionType.WITHDRAW,
        "transaction_method": TransactionMethod.MFS,
        "fee_type": FeeType.WITHDRAWAL_FEE,
        "calculation_type": FeeCalculationType.PERCENTAGE,
        "fee_value": Decimal("1.50"),
        "minimum_fee": Decimal("10"),
        "maximum_fee": Decimal("50"),
        "fee_payer": FeePayer.SENDER,
    },
    {
        "transaction_type": TransactionType.WITHDRAW,
        "transaction_method": TransactionMethod.BANK,
        "fee_type": FeeType.WITHDRAWAL_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("10"),
        "fee_payer": FeePayer.SENDER,
    },

    # SEND MONEY
    {
        "transaction_type": TransactionType.SEND_MONEY,
        "transaction_method": TransactionMethod.INTERNAL,
        "fee_type": FeeType.TRANSFER_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("0"),
        "fee_payer": FeePayer.PLATFORM,
    },
    {
        "transaction_type": TransactionType.SEND_MONEY,
        "transaction_method": TransactionMethod.EXTERNAL,
        "fee_type": FeeType.TRANSFER_FEE,
        "calculation_type": FeeCalculationType.PERCENTAGE,
        "fee_value": Decimal("1.00"),
        "minimum_fee": Decimal("5"),
        "maximum_fee": Decimal("50"),
        "fee_payer": FeePayer.SENDER,
    },
    {
        "transaction_type": TransactionType.SEND_MONEY,
        "transaction_method": TransactionMethod.BANK,
        "fee_type": FeeType.TRANSFER_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("10"),
        "fee_payer": FeePayer.SENDER,
    },
    {
        "transaction_type": TransactionType.SEND_MONEY,
        "transaction_method": TransactionMethod.MFS,
        "fee_type": FeeType.TRANSFER_FEE,
        "calculation_type": FeeCalculationType.PERCENTAGE,
        "fee_value": Decimal("1.00"),
        "minimum_fee": Decimal("5"),
        "maximum_fee": Decimal("30"),
        "fee_payer": FeePayer.SENDER,
    },

    # PAYMENT
    {
        "transaction_type": TransactionType.PAYMENT,
        "transaction_method": TransactionMethod.MERCHANT,
        "fee_type": FeeType.SERVICE_FEE,
        "calculation_type": FeeCalculationType.PERCENTAGE,
        "fee_value": Decimal("1.00"),
        "minimum_fee": Decimal("0"),
        "maximum_fee": Decimal("100"),
        "fee_payer": FeePayer.MERCHANT,
    },

    # BILL PAYMENT
    {
        "transaction_type": TransactionType.BILL_PAYMENT,
        "transaction_method": TransactionMethod.EXTERNAL,
        "fee_type": FeeType.CONVENIENCE_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("5"),
        "fee_payer": FeePayer.PLATFORM,
    },

    # MOBILE RECHARGE
    {
        "transaction_type": TransactionType.MOBILE_RECHARGE,
        "transaction_method": TransactionMethod.EXTERNAL,
        "fee_type": FeeType.PROCESSING_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("0"),
        "fee_payer": FeePayer.PLATFORM,
    },

    # DONATION
    {
        "transaction_type": TransactionType.DONATION,
        "transaction_method": TransactionMethod.INTERNAL,
        "fee_type": FeeType.SERVICE_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("0"),
        "fee_payer": FeePayer.PLATFORM,
    },

    # EDUCATION FEE
    {
        "transaction_type": TransactionType.EDUCATION_FEE,
        "transaction_method": TransactionMethod.EXTERNAL,
        "fee_type": FeeType.PROCESSING_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("0"),
        "fee_payer": FeePayer.PLATFORM,
    },

    # REWARD
    {
        "transaction_type": TransactionType.REWARD,
        "transaction_method": TransactionMethod.INTERNAL,
        "fee_type": FeeType.SERVICE_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("0"),
        "fee_payer": FeePayer.PLATFORM,
    },

    # CASHBACK
    {
        "transaction_type": TransactionType.CASHBACK,
        "transaction_method": TransactionMethod.INTERNAL,
        "fee_type": FeeType.SERVICE_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("0"),
        "fee_payer": FeePayer.PLATFORM,
    },

    # REFUND
    {
        "transaction_type": TransactionType.REFUND,
        "transaction_method": TransactionMethod.INTERNAL,
        "fee_type": FeeType.SERVICE_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("0"),
        "fee_payer": FeePayer.PLATFORM,
    },

    # REVERSAL
    {
        "transaction_type": TransactionType.REVERSAL,
        "transaction_method": TransactionMethod.INTERNAL,
        "fee_type": FeeType.SERVICE_FEE,
        "calculation_type": FeeCalculationType.FIXED,
        "fee_value": Decimal("0"),
        "fee_payer": FeePayer.PLATFORM,
    },
]




class SetupServices(UserRepository):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request
    
    def create_default_admin(
        self,
        email_address: str,
        password: str,
        full_name: str
    ):
        """
        Create default admin automatically when new DC/server is created.
        """

        existing_admin = self.db.query(AdminTable).first()

        if existing_admin:
            return existing_admin

        admin = AdminTable(
            admin_id=Generators.generate_id("admin"),
            email_address=email_address,
            password_hash=Hashing.create_hash(password),

            full_name=full_name,
            profile_image_url=None,

            totp_enabled=False,
            totp_secret=None,

            role=AdminRole.SUPER_ADMIN,
            permissions='["ALL"]',

            is_active=True,
            is_super_admin=True,

            last_login_at=None,
            last_ip_address=None
        )

        self.db.add(admin)
        self.db.commit()
        self.db.refresh(admin)

        return admin

    def create_default_user(
        self,
        email: str,
        password: str,
        full_name: str
    ):
        """
        Create default user automatically when new DC/server is created.
        """
        if not all([email, password, full_name]):
            print("Default user skipped: DEFAULT_USER_EMAIL, DEFAULT_USER_PASSWORD, or DEFAULT_USER_NAME is missing.")
            return None

        country = self.db.query(CountryTable).filter(
            CountryTable.country_code == "+88"
        ).first()

        if not country:
            country = CountryTable(
                country_id=Generators.generate_id("country"),
                country_name="Bangladesh",
                country_code="+88",
                flag_emoji="🇧🇩",
                currency="BDT",
                currency_symbol="৳",
                status=ActivityStatus.ACTIVE,
                country_iso="BD"
            )
            self.db.add(country)
            self.db.flush()

        total_accounts = self.db.query(AccountTable).count()

        if total_accounts > 0:
            existing_user = self.db.query(AccountTable).first()
            return existing_user


        user: AccountTable = self.create_new_user(
            full_name=full_name,
            email_address=email,
            phone_number="01234567890",
            country_code=country.country_code,
            user_password=password,
            profile_image_url=None,

            device_uuid="default-device-uuid",
            device_name="default-device-name",
            device_type="default-device-type",
            platform="default-platform",
            referral_account=None
        )

        return user

    def add_default_countries(self) -> None:
        """
        Add default countries to the database when new DC/server is created.
        """
        existing_countries = self.db.query(CountryTable).first()

        if existing_countries:
            return existing_countries

        default_countries = [
            {
                "country_id": Generators.generate_id("country"),
                "country_name": "India",
                "country_code": "+91",
                "flag_emoji": "🇮🇳",
                "currency": "Indian Rupee",
                "currency_symbol": "₹",
                "status": ActivityStatus.ACTIVE,
                "country_iso": "IN"
            },
            {
                "country_id": Generators.generate_id("country"),
                "country_name": "Bangladesh",
                "country_code": "+88",
                "flag_emoji": "🇧🇩",
                "currency": "BDT",
                "currency_symbol": "৳",
                "status": ActivityStatus.ACTIVE,
                "country_iso": "BD"
            },
            {
                "country_id": Generators.generate_id("country"),
                "country_name": "United States",
                "country_code": "+1",
                "flag_emoji": "🇺🇸",
                "currency": "US Dollar",
                "currency_symbol": "$",
                "status": ActivityStatus.ACTIVE,
                "country_iso": "US"
            },
            {
                "country_id": Generators.generate_id("country"),
                "country_name": "United Kingdom",
                "country_code": "+44",
                "flag_emoji": "🇬🇧",
                "currency": "British Pound Sterling",
                "currency_symbol": "£",
                "status": ActivityStatus.ACTIVE,
                "country_iso": "GB"
            }
        ]

        for country in default_countries:
            country_entry = CountryTable(
                country_id=country["country_id"],
                country_name=country["country_name"],
                country_code=country["country_code"],
                flag_emoji=country["flag_emoji"],
                currency=country["currency"],
                currency_symbol=country["currency_symbol"],
                status=country["status"],
                country_iso=country["country_iso"]
            )
            self.db.add(country_entry)

        self.db.commit()

    def create_settings(self):
        settings = {
            "email_settings": {
                "enabled": True
            },
            "push_settings": {
                "enabled": True
            },
            "sms_settings": {
                "enabled": False
            },
            "signup_settings": {
                "google_signup": True
            },
            "signin_settings": {
                "enabled": True
            },
            "recharge_settings": {
                "min": 10,
                "max": 1000
            }
        }

        # Get all existing keys in one query to avoid N+1 overhead
        existing_keys = {c.key for c in self.db.query(AppConfigTable.key).all()}

        # check existing keys individually
        for key, val in settings.items():
            if key not in existing_keys:
                config_entry = AppConfigTable(key=key, value=val)
                self.db.add(config_entry)

        self.db.commit()

        return True

    def seed_transaction_fees(self):
        now = datetime.now(timezone.utc)

        try:
            for fee in DEFAULT_TRANSACTION_FEES:
                exists = (
                    self.db.query(TransactionFeeTable)
                    .filter(
                        TransactionFeeTable.transaction_type == fee["transaction_type"],
                        TransactionFeeTable.transaction_method == fee["transaction_method"],
                        TransactionFeeTable.fee_type == fee["fee_type"],
                        TransactionFeeTable.is_active.is_(True),
                    ).first()
                )

                if exists:
                    continue

                self.db.add(
                    TransactionFeeTable(
                        fee_id=str(uuid4()),
                        effective_from=now,
                        is_active=True,
                        **fee,
                    )
                )

            self.db.commit()

        except Exception:
            self.db.rollback()
            raise

