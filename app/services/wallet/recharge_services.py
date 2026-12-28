from fastapi import HTTPException, BackgroundTasks, Request, status
from sqlalchemy.orm import Session
from decimal import Decimal

from app.constants import String, AnsiColor
from app.models import MobileOperatorTable, AdminTable
from app.enums import NotificationType, ActivityStatus, TransactionType
from app.schema import MobileRechargeRequest, NewOperatorRequest, OperatorDeactivateRequest, OperatorActivateRequest, GlobalResponse
from app.services.auth.token_service import TokenGenerators
from app.utils import Generators

from app.services.admin.admin_verification import AdminVerificationService
from app.services.auth.user_verification import UserVerificationService
from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent
from app.services.transaction.transaction_service import TransactionService



class RechargeServices(TokenGenerators):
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

    def _is_admin_request(self) -> bool:
        try:
            AdminVerificationService(db=self.db, request=self.request).verify_authorization()
            return True
        except HTTPException:
            return False

    def _operator_to_dict(self, operator: MobileOperatorTable, include_admin_fields: bool = False) -> dict:
        data = {
            "operator_id": operator.operator_id,
            "operator_name": operator.operator_name,
            "country_code": operator.country_code,
            "logo_url": operator.logo_url
        }

        if include_admin_fields:
            data.update({
                "status": operator.status.value if operator.status else None,
                "operator_api": operator.operator_api,
                "meta_data": operator.meta_data,
                "created_at": operator.created_at.isoformat() if operator.created_at else None,
                "updated_at": operator.updated_at.isoformat() if operator.updated_at else None
            })

        return data
    
    def get_operators(self, country_code: str) -> GlobalResponse:
        try:
            if country_code and not country_code.startswith("+"):
                country_code = "+" + country_code

            is_admin_request = self._is_admin_request()
            query = self.db.query(MobileOperatorTable)

            if not is_admin_request:
                query = query.filter(MobileOperatorTable.status == ActivityStatus.ACTIVE)

            # Optional filter
            if country_code:
                query = query.filter(
                    MobileOperatorTable.country_code == country_code
                )

            operators = query.order_by(MobileOperatorTable.created_at.desc()).all()

            # if not operators:
            #     raise HTTPException(
            #         status_code=status.HTTP_404_NOT_FOUND, 
            #         detail="Mobile operators not found"
            #     )

            operators_list = [
                self._operator_to_dict(
                    operator=operator,
                    include_admin_fields=is_admin_request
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
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)
    
    def mobile_recharge(
        self,
        payload: MobileRechargeRequest
    ) -> GlobalResponse:
        try:
            operator_id = payload.operator_id
            number = payload.number.strip()
            amount = Decimal(str(payload.amount))
            reference = payload.reference

            if amount <= 0:
                raise HTTPException(status_code=400, detail="Amount must be greater than zero")
            if not number:
                raise HTTPException(status_code=400, detail="Mobile number is required")

            user = UserVerificationService(
                db=self.db, request=self.request
            ).verify_authorization(advance_check=True, user_password=payload.user_password)

            operator = self.db.query(MobileOperatorTable).filter(
                MobileOperatorTable.operator_id == operator_id,
                MobileOperatorTable.status == ActivityStatus.ACTIVE
            ).first()

            if not operator:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Mobile operator not found"
                )

            transaction = TransactionService(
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
                    "amount": float(amount),
                    "service_charge": float(service_charge),
                    "total_deducted": float(total),
                    "status": transaction.status.value
                }
            )

        except HTTPException:
            self.db.rollback()
            raise

        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def add_new_operator(self, payload: NewOperatorRequest) -> GlobalResponse:
        try:
            user: AdminTable = AdminVerificationService(
                db=self.db, background_tasks=self.background_tasks, request=self.request
            ).verify_authorization(advance_check=True, admin_password=payload.user_password)
            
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
                operator_api=payload.operator_api,
                status=ActivityStatus.PENDING,   # default
                meta_data={"request_admin_id": user.admin_id}
            )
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
                        user_id=user.admin_id,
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
                print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     Notification failed: {e}")
                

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
                    "operator_api": new_operator.operator_api,
                    "status": new_operator.status.value
                }
            )

        except HTTPException:
            self.db.rollback()
            raise

        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def update_operator(self, payload: NewOperatorRequest) -> GlobalResponse:
        try:
            AdminVerificationService(
                db=self.db,
                background_tasks=self.background_tasks,
                request=self.request,
            ).verify_authorization(advance_check=True, admin_password=payload.user_password)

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
            operator.operator_api = payload.operator_api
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
                    "operator_api": operator.operator_api,
                    "status": operator.status.value,
                },
            )
        except HTTPException:
            self.db.rollback()
            raise
        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def deactivate_operator(self, payload: OperatorDeactivateRequest):
        try:
            user = AdminVerificationService(
                db=self.db, background_tasks=self.background_tasks, request=self.request
            ).verify_authorization(advance_check=True, admin_password=payload.user_password)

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
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def activate_operator(self, payload: OperatorActivateRequest):
        try:
            user = AdminVerificationService(
                db=self.db, background_tasks=self.background_tasks, request=self.request
            ).verify_authorization(advance_check=True, admin_password=payload.user_password)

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
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)



