from fastapi import HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.core.database import get_db
from app.utils import Generators, Hashing, Validator, Helpers
from app.models import AccountTable, UserProfileTable, WalletTable, SettingsTable, SessionTable
from app.utils.hashing import Hashing
from app.constants.string import String



class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def check_user_already_exists(
            self,
            email: str = None,
            phone: str = None,
            country_code: str = None
        ) -> AccountTable | None:
            filters = []
    
            if email:
                filters.append(AccountTable.email_address == email)
    
            if phone:
                phone_filter = AccountTable.phone_number == phone
    
                if country_code:
                    phone_filter = phone_filter & (AccountTable.country_code == country_code)
    
                filters.append(phone_filter)
    
            if not filters:
                return None
    
            user: AccountTable = self.db.query(AccountTable).filter(or_(*filters)).first()
    
            return user
            
    def create_new_user(
        self,
        full_name: str,
        email_address: str,
        phone_number: str,
        country_code: str,
        user_password: str,
        profile_image_url: str,

        device_uuid: str,
        device_name: str,
        device_type: str,
        platform: str,

        referral_account: str = None,
        password_is_hashed: bool = False
    ) -> AccountTable | None:
            account_id: str = Generators.generate_id("user")
            account_number: str = Generators.generate_account_number()

            # Create account for new user
            account = AccountTable(
                account_id=account_id,
                email_address=email_address,
                country_code=country_code,
                phone_number=phone_number,
                password_hash=(
                    user_password if password_is_hashed else Hashing.create_hash(user_password)
                ) if user_password else None,
                account_number=account_number
            )
            self.db.add(account)
            self.db.flush()

            # Create user profile for new user
            profile = UserProfileTable(
                account_id=account_id,
                full_name=full_name,
                profile_image_url=profile_image_url,
                referral_account=referral_account
            )
            self.db.add(profile)
            self.db.flush()

            # Create wallet for new user
            wallet = WalletTable(account_id=account_id)
            self.db.add(wallet)
            self.db.flush()
            
    
            # create settings
            settings = SettingsTable(account_id=account_id)
            self.db.add(settings)
            self.db.flush()
        
            # create session
            # session = SessionTable(
            #     account_id=account_id,
            #     fcm_token=None,
            #     access_token_hash=None,
            #     refresh_token_hash=None,
            #     device_uuid=device_uuid,
            #     device_id=device_id,
            #     last_ip_address=ip
            # )
            # self.db.add(session)
            # self.db.flush()
    
            return account
    
        
    
