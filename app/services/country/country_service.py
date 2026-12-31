from fastapi import HTTPException, Request, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.logger import app_logger

from app.constants import String
from app.models import CountryTable, AdminTable
from app.enums import ActivityStatus, NotificationType
from app.schema import CountryResponse, NewCountryRequest, GlobalResponse, DisableCountryRequest
from app.services.auth.token_service import TokenGenerators
from app.utils import Generators, Hashing

from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent



class CountryService():
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    def get_active_countries(self) -> GlobalResponse:
        """
        Fetch all countries with ACTIVE status.
        """
        try:
            country = self.db.query(CountryTable).filter(
                CountryTable.status == ActivityStatus.ACTIVE
            ).all()

            countrys = [CountryResponse.model_validate(p) for p in country]
            app_logger.debug("Active country list retrieved: count=%s", len(countrys))

            return GlobalResponse(
                success=True,
                message="Supported Countries",
                data={
                    "countries": countrys
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception("Active country list retrieval failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )


class CountryServiceAdmin(TokenGenerators):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    def get_all_country(self):
        try:
            country = self.db.query(CountryTable).all()

            countrys = [CountryResponse.model_validate(p) for p in country]
            app_logger.debug("Active country list retrieved: count=%s", len(countrys))

            return GlobalResponse(
                success=True,
                message="Supported Countries",
                data={
                    "countries": countrys
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception("Active country list retrieval failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def add_new_country(
        self,
        payload: NewCountryRequest
    ) -> GlobalResponse:
        """
        Logic to validate and create a new country record.
        """
        try:
            requester = self._verify_requester(payload)
            user = requester["user"]

            country_name: str = payload.country_name
            country_code: str = payload.country_code
            flag_emoji: str = payload.flag_emoji
            currency: str = payload.currency
            currency_symbol: str = payload.currency_symbol

            country_id = Generators.generate_id("country")

            # check existin
            country = self.db.query(CountryTable).filter(
                CountryTable.country_name == country_name,
                CountryTable.country_code == country_code,
                CountryTable.currency == currency
            ).first()

            if country:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=String.COUNTRIES_ALREADY_EXISTS
                )

            # create new country
            country = CountryTable(
                counrty_id=country_id,
                counrty_name=country_name,
                counrty_code=country_code,
                flag_emoji=flag_emoji,
                currency=currency,
                currency_symbol=currency_symbol,
                meta_data= {
                    "request_user": requester["meta"]
                }
            )
            self.db.add(country)
            self.db.flush()

            # real time notification
            if user:
                NotificationServices(
                    db=self.db,
                    background_tasks=self.background_tasks
                ).send_notification(
                    NotificationData(
                        user_id=user.account_id,
                        title="New Country Added Request Received",
                        template="admin.custom",
                        context={
                            "body": f"Your request to add {name} has been received and is being processed.",
                        },
                        noty_type=NotificationType.REQUEST
                    )
                )

            self.db.commit()
            self.db.refresh(country)
            app_logger.info("Country created: country_id=%s", country.counrty_id)

            return GlobalResponse(
                success=True,
                message="Country Added Successfully",
                data={
                    "country_id": country.country_id,
                    "country_name": country.country_name,
                    "country_code": country.country_code,
                    "flag_emoji": country.flag_emoji,
                    "currency": country.currency,
                    "currency_symbol": country.currency_symbol
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Country creation failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )
    
    def edit_country(
        self,
        country_id: str,
        payload: NewCountryRequest
    ) -> GlobalResponse:
        try:
            self._verify_requester(payload)

            country = self.db.query(CountryTable).filter(
                CountryTable.counrty_id == country_id
            ).first()

            if not country:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=String.NO_COUNTRY_FOUND
                )

            existing_country = self.db.query(CountryTable).filter(
                CountryTable.counrty_id != country_id,
                CountryTable.counrty_name == payload.counrty_name
            ).first()

            if existing_country:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=String.COUNTRIES_ALREADY_EXISTS
                )

            country.counrty_name = payload.counrty_name
            country.counrty_code = payload.counrty_code
            country.flag_emoji = payload.flag_emoji
            country.currency = payload.currency
            country.currency_symbol = payload.currency_symbol

            self.db.commit()
            self.db.refresh(country)
            app_logger.info("Country updated: country_id=%s", country.counrty_id)

            return GlobalResponse(
                success=True,
                message="Country Updated Successfully",
                data={
                    "country_id": country.counrty_id,
                    "country_name": country.counrty_name,
                    "country_code": country.counrty_code,
                    "flag_emoji": country.flag_emoji,
                    "currency": country.currency,
                    "currency_symbol": country.currency_symbol
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Country update failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )
    
    def inactive_country(
        self,
        payload: DisableCountryRequest
    ) -> GlobalResponse:
        """
        Logic to validate and create a new country record.
        """
        try:
            self._verify_requester(payload)

            # check existin
            country = self.db.query(CountryTable).filter(
                CountryTable.counrty_id == payload.counrty_id
            ).first()

            if not country:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=String.NO_COUNTRY_FOUND
                )

            if (country.status == ActivityStatus.INACTIVE):
                raise HTTPException(
                    status_code=409,
                    detail="Country Alrady Inactive"
                )

            country.status = ActivityStatus.INACTIVE

            self.db.commit()
            self.db.refresh(country)
            app_logger.info("Country deactivated: country_id=%s", country.counrty_id)

            return GlobalResponse(
                success=True,
                message="Country INACTIVE Successfully",
                data={}
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Country deactivation failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def active_country(
        self,
        payload: DisableCountryRequest
    ) -> GlobalResponse:
        """
        Logic to validate and create a new country record.
        """
        try:
            self._verify_requester(payload)

            # check existin
            country = self.db.query(CountryTable).filter(
                CountryTable.counrty_id == payload.counrty_id
            ).first()

            if not country:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=String.NO_COUNTRY_FOUND
                )

            if (country.status == ActivityStatus.ACTIVE):
                raise HTTPException(
                    status_code=409,
                    detail="Country Alrady Active"
                )

            country.status = ActivityStatus.ACTIVE

            self.db.commit()
            self.db.refresh(country)
            app_logger.info("Country activated: country_id=%s", country.counrty_id)

            return GlobalResponse(
                success=True,
                message="Country ACTIVE Successfully",
                data={}
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Country activation failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    