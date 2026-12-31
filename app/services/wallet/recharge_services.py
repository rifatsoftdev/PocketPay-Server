from fastapi import HTTPException, BackgroundTasks, Request, status
from sqlalchemy.orm import Session
from decimal import Decimal

from app.core.logger import app_logger
from app.constants import String
from app.models import (
    MobileOperatorConfigurationTable,
    MobileOperatorTable,
    AdminTable,
    AccountTable,
    TransactionTable,
)
from app.enums import NotificationType, ActivityStatus, TransactionType
from app.schema import (
    MobileRechargeRequest,
    NewOperatorRequest,
    UpdateOperatorRequest,
    OperatorDeactivateRequest,
    OperatorActivateRequest,
    GlobalResponse,
)
from app.utils import Generators

from app.services.notification.notification_services import NotificationServices, NotificationData
from app.services.transaction.transaction_service import TransactionService



class RechargeBaseServices():
    def _operator_to_dict(
        self,
        operator: MobileOperatorTable,
        include_admin_fields: bool = False
    ) -> dict:
        data = {
            "operator_id": operator.operator_id,
            "operator_name": operator.operator_name,
            "country_code": operator.country_code,
            "logo_url": operator.logo_url
        }

        if include_admin_fields:
            data.update({
                "status": operator.status.value if operator.status else None,
                "configuration": self._configuration_to_dict(
                    next(
                        (configuration for configuration in operator.configurations if configuration.is_primary),
                        operator.configurations[0] if operator.configurations else None,
                    )
                ),
                "meta_data": operator.meta_data,
                "created_at": operator.created_at.isoformat() if operator.created_at else None,
                "updated_at": operator.updated_at.isoformat() if operator.updated_at else None
            })

        return data

    @staticmethod
    def _configuration_to_dict(
        configuration: MobileOperatorConfigurationTable | None,
    ) -> dict | None:
        if configuration is None:
            return None

        return {
            "config_id": configuration.config_id,
            "provider_name": configuration.provider_name,
            "api_base_url": configuration.api_base_url,
            "api_endpoint": configuration.api_endpoint,
            "http_method": configuration.http_method,
            "authentication_type": configuration.authentication_type,
            "request_config": configuration.request_config,
            "response_config": configuration.response_config,
            "is_primary": configuration.is_primary,
            "status": configuration.status.value if configuration.status else None,
            "meta_data": configuration.meta_data,
        }

    
class RechargeServices(RechargeBaseServices):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        super().__init__()
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    def get_operators(self) -> GlobalResponse:
        try:
            user: AccountTable = self.request.state.user
            
            query = self.db.query(MobileOperatorTable).filter(
                MobileOperatorTable.status == ActivityStatus.ACTIVE,
                MobileOperatorTable.country_code == user.country_code
            )

            operators = query.order_by(MobileOperatorTable.created_at.desc()).all()

            operators_list = [
                self._operator_to_dict(
                    operator=operator
                )
                for operator in operators
            ]

            return GlobalResponse(
                success=True,
                message="Mobile operators fetched successfully",
                data={
                    "operators": operators_list
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception(e)
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)
    
    def mobile_recharge(
        self,
        payload: MobileRechargeRequest
    ) -> GlobalResponse:
        try:
            user: AccountTable = self.request.state.user

            operator_id = payload.operator_id
            number = payload.phone_number.strip()
            amount = Decimal(str(payload.amount))
            reference = payload.reference

            if amount <= 0:
                raise HTTPException(status_code=400, detail="Amount must be greater than zero")
            
            if not number:
                raise HTTPException(status_code=400, detail="Mobile number is required")

            operator = self.db.query(MobileOperatorTable).filter(
                MobileOperatorTable.operator_id == operator_id,
                MobileOperatorTable.country_code == user.country_code,
                MobileOperatorTable.status == ActivityStatus.ACTIVE
            ).first()

            if not operator:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Mobile operator not found"
                )

            transaction: TransactionTable = TransactionService(
                db=self.db,
                background_tasks=self.background_tasks,
                request=self.request,
            ).process_external_transaction(
                sender_account=user,
                amount=amount,
                tnx_type=TransactionType.MOBILE_RECHARGE,
                receiver_account=number,
                reference=reference,
                account_id=operator.operator_id,
                account_name=operator.operator_name,
                meta_data={"country_code": operator.country_code},
            )
            transaction_id = transaction.transaction_id
            service_charge = transaction.service_charge or Decimal("0")
            total = amount + service_charge
            
            return GlobalResponse(
                success=True,
                message="Mobile recharge successfully",
                data={
                    "transaction_id": transaction_id,
                    "amount": amount,
                    "service_charge": service_charge,
                    "total_deducted": total,
                    "status": transaction.status.value
                }
            )

        except HTTPException:
            self.db.rollback()
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception(e)

            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)


class RechargeServicesAdmin(RechargeBaseServices):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        super().__init__()
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    def get_operators(self) -> GlobalResponse:
        try:
            admin: AdminTable = self.request.state.admin

            operators = (
                self.db.query(MobileOperatorTable)
                .order_by(MobileOperatorTable.created_at.desc())
                .all()
            )

            operators_list = [
                self._operator_to_dict(
                    operator=operator
                )
                for operator in operators
            ]

            return GlobalResponse(
                success=True,
                message="Mobile operators fetched successfully",
                data={
                    "operators": operators_list
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception(e)
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)
        
    def add_new_operator(self, payload: NewOperatorRequest) -> GlobalResponse:
        try:
            admin: AdminTable = self.request.state.admin
            
            # 🔍 Duplicate operator check (same name + country)
            existing_operator = self.db.query(MobileOperatorTable).filter(
                MobileOperatorTable.operator_name == payload.operator_name,
                MobileOperatorTable.country_code == payload.country_code
            ).first()

            if existing_operator:
                raise HTTPException(
                    status_code=409,
                    detail="Operator already exists for this country"
                )

            operator_id = Generators.generate_id("operator")

            # 🧱 Create operator object
            new_operator = MobileOperatorTable(
                operator_id=operator_id,
                operator_name=payload.operator_name,
                country_code=payload.country_code,
                logo_url=payload.logo_url,
                status=ActivityStatus.PENDING,   # default
                meta_data={"request_admin_id": admin.admin_id}
            )
            configuration = MobileOperatorConfigurationTable(
                config_id=Generators.generate_id("operator_config"),
                **payload.configuration.model_dump(),
                is_primary=True,
                status=ActivityStatus.PENDING,
            )
            new_operator.configurations.append(configuration)
            self.db.add(new_operator)
            self.db.flush()

            
            # real time notification
            try:
                notificationServices = NotificationServices(
                    db=self.db,
                    background_tasks=self.background_tasks
                )

                notificationServices.send_notification(
                    NotificationData(
                        user_id=admin.admin_id,
                        template="operator.added",
                        context={
                            "operator_name": new_operator.operator_name,
                            "country_code": new_operator.country_code,
                            "operator_id": new_operator.operator_id,
                            "status": new_operator.status.value
                        },
                        noty_type=NotificationType.OPERATOR_UPDATE.value
                    )
                )

            except Exception as e:
                app_logger.exception(f"Notification failed: {e}")
                

            # db commit and refresh
            self.db.commit()
            self.db.refresh(new_operator)

            return GlobalResponse(
                success=True,
                message="New operator added successfully",
                data={
                    "operator_id": new_operator.operator_id,
                    "operator_name": new_operator.operator_name,
                    "country_code": new_operator.country_code,
                    "logo_url": new_operator.logo_url,
                    "configuration": self._configuration_to_dict(configuration),
                    "status": new_operator.status.value
                }
            )

        except HTTPException:
            self.db.rollback()
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception(e)
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def update_operator(self, payload: UpdateOperatorRequest) -> GlobalResponse:
        try:
            admin: AdminTable = self.request.state.admin

            operator = self.db.query(MobileOperatorTable).filter(
                MobileOperatorTable.operator_id == payload.operator_id
            ).first()

            if not operator:
                raise HTTPException(status_code=404, detail="Mobile operator not found")

            duplicate = self.db.query(MobileOperatorTable).filter(
                MobileOperatorTable.operator_name == payload.operator_name,
                MobileOperatorTable.country_code == payload.country_code,
                MobileOperatorTable.operator_id != operator.operator_id,
            ).first()

            if duplicate:
                raise HTTPException(status_code=409, detail="Operator already exists for this country")

            operator.operator_name = payload.operator_name
            operator.country_code = payload.country_code
            operator.logo_url = payload.logo_url
            configuration = next(
                (item for item in operator.configurations if item.is_primary),
                None,
            )
            if configuration is None:
                configuration = MobileOperatorConfigurationTable(
                    config_id=Generators.generate_id("operator_config"),
                    operator_id=operator.operator_id,
                    is_primary=True,
                    status=ActivityStatus.PENDING,
                )
                operator.configurations.append(configuration)

            for field, value in payload.configuration.model_dump(exclude_unset=True).items():
                setattr(configuration, field, value)
            configuration.is_primary = True
            self.db.commit()
            self.db.refresh(operator)

            return GlobalResponse(
                success=True,
                message="Operator updated successfully",
                data={
                    "operator_id": operator.operator_id,
                    "operator_name": operator.operator_name,
                    "country_code": operator.country_code,
                    "logo_url": operator.logo_url,
                    "configuration": self._configuration_to_dict(configuration),
                    "status": operator.status.value,
                },
            )
        
        except HTTPException:
            self.db.rollback()
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception(e)
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def activate_operator(self, payload: OperatorActivateRequest):
        try:
            admin: AdminTable = self.request.state.admin

            operator = self.db.query(MobileOperatorTable).filter(
                MobileOperatorTable.operator_id == payload.operator_id
            ).first()

            if not operator:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Mobile operator not found"
                )

            operator.status = ActivityStatus.ACTIVE
            self.db.commit()
            self.db.refresh(operator)

            return GlobalResponse(
                success=True,
                message="Operator activated successfully",
                data={
                    "operator_id": operator.operator_id,
                    "status": operator.status.value
                }
            )

        except HTTPException:
            self.db.rollback()
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception(e)
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def deactivate_operator(self, payload: OperatorDeactivateRequest):
        try:
            admin: AdminTable = self.request.state.admin

            operator = self.db.query(MobileOperatorTable).filter(
                MobileOperatorTable.operator_id == payload.operator_id
            ).first()

            if not operator:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Mobile operator not found"
                )

            operator.status = ActivityStatus.INACTIVE
            self.db.commit()
            self.db.refresh(operator)

            return GlobalResponse(
                success=True,
                message="Operator deactivated successfully",
                data={
                    "operator_id": operator.operator_id,
                    "status": operator.status.value
                }
            )

        except HTTPException:
            self.db.rollback()
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception(e)
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    

