import uuid
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import BackgroundTasks

from app.enums import ActivityStatus
from app.models import CountryTable, MobileOperatorConfigurationTable, MobileOperatorTable
from app.schema.recharge_schemas import (
    NewOperatorRequest,
    OperatorConfigurationRequest,
    UpdateOperatorRequest,
)
from app.services.wallet.recharge_services import RechargeServicesAdmin
from app.utils import Generators


def test_add_and_update_operator_persist_configuration(db):
    unique_id = uuid.uuid4().hex
    country = CountryTable(
        country_id=Generators.generate_id("country"),
        country_name=f"Operator Test {unique_id}",
        country_code=f"+{unique_id[:3]}",
        country_iso=unique_id[:3].upper(),
        flag_emoji="",
        currency="TST",
        currency_symbol="T",
    )
    db.add(country)
    db.flush()

    admin = SimpleNamespace(admin_id=f"admin-{unique_id}")
    request = SimpleNamespace(state=SimpleNamespace(admin=admin))
    service = RechargeServicesAdmin(db, BackgroundTasks(), request)
    operator_id = None

    try:
        with patch(
            "app.services.wallet.recharge_services.NotificationServices.send_notification",
            return_value=True,
        ):
            created = service.add_new_operator(
                NewOperatorRequest(
                    user_password="unused-by-service",
                    operator_name="Test operator",
                    country_code=country.country_code,
                    configuration=OperatorConfigurationRequest(
                        provider_name="Test provider",
                        api_base_url="https://old.example",
                        api_endpoint="/recharge",
                        authentication_type="bearer",
                        credentials={"token": "secret"},
                    ),
                )
            )

            operator_id = created.data["operator_id"]
            configuration = (
                db.query(MobileOperatorConfigurationTable)
                .filter_by(operator_id=operator_id)
                .one()
            )
            assert configuration.status == ActivityStatus.PENDING
            assert created.data["configuration"]["api_base_url"] == "https://old.example"
            assert "credentials" not in created.data["configuration"]

            updated = service.update_operator(
                UpdateOperatorRequest(
                    operator_id=operator_id,
                    user_password="unused-by-service",
                    operator_name="Updated operator",
                    country_code=country.country_code,
                    configuration=OperatorConfigurationRequest(
                        provider_name="Updated provider",
                        api_base_url="https://new.example",
                        api_endpoint="/v2/recharge",
                        authentication_type="bearer",
                    ),
                )
            )

        db.refresh(configuration)
        assert updated.data["operator_name"] == "Updated operator"
        assert configuration.provider_name == "Updated provider"
        assert configuration.api_base_url == "https://new.example"
        assert configuration.api_endpoint == "/v2/recharge"
        assert configuration.credentials == {"token": "secret"}
    finally:
        if operator_id is not None:
            operator = db.query(MobileOperatorTable).filter_by(operator_id=operator_id).one_or_none()
            if operator is not None:
                db.delete(operator)
        db.delete(country)
        db.commit()
