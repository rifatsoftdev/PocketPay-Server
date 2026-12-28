# PocketPay-Server/app/services/notification/notification_services.py

import inspect

from fastapi import BackgroundTasks, Request
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from app.core.logger import app_logger
from app.enums import NotificationCreator, NotificationType
from app.integrations import email_manager, firebase_push_manager, websocket_push_manager,sms_manager
from app.models import NotificationTable

from app.services.notification.event_aliases import NOTIFICATION_EVENT_ALIASES
from app.services.notification.notification_event import NotificationEvent
from app.services.notification.template_registry import NOTIFICATION_TEMPLATE_REGISTRY

from app.templates import *
from app.utils import Generators

from app.websocket.manager import manager



class NotificationData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    account_id: str | None = None
    email_address: str | None = None
    phone_number: str | None = None
    fcm_token: str | None = None

    notification_event: NotificationEvent | str | None = None
    title: str | None = None
    body: str | None = None
    notification_template: str | None = None
    template_context: dict = Field(default_factory=dict)
    template_data: dict = Field(default_factory=dict)

    send_push: bool = False
    send_email: bool = False
    send_sms: bool = False

    add_push_histort: bool = False

    push_payload: dict = Field(default_factory=dict)
    notification_type: NotificationType = NotificationType.DEFAULT
    notification_creator: NotificationCreator = NotificationCreator.SYSTEM
    image_url: str | None = None
    notification_metadata: dict = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def map_legacy_field_names(cls, values):
        if not isinstance(values, dict):
            return values

        values = values.copy()
        aliases = {
            "account_id": ("user_id", "target_id"),
            "notification_event": ("event",),
            "notification_template": ("template",),
            "template_context": ("context",),
            "template_data": ("data",),
            "send_push": ("push",),
            "send_email": ("email",),
            "send_sms": ("sms",),
            "push_payload": ("payload",),
            "notification_type": ("noty_type", "type"),
            "notification_creator": ("creator",),
            "image_url": ("img_url",),
            "notification_metadata": ("metadata",),
        }
        for field_name, old_names in aliases.items():
            if field_name not in values:
                for old_name in old_names:
                    if old_name in values:
                        values[field_name] = values[old_name]
                        break
        return values


class NotificationServices:
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request = None,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    def _get_channels(self, data: NotificationData) -> list[str]:
        # Convert boolean flags into a stable channel list.
        channels = []

        if data.send_email:
            channels.append("email")
        if data.send_sms:
            channels.append("sms")
        if data.send_push:
            channels.append("push")

        return channels

    def _get_event(self, data: NotificationData) -> NotificationEvent | None:
        # New code passes notification_event; old template names remain supported.
        event = data.notification_event or data.notification_template
        if event is None:
            return None

        if isinstance(event, NotificationEvent):
            return event

        event_key = str(event).strip().lower()
        if event_key in NOTIFICATION_EVENT_ALIASES:
            return NOTIFICATION_EVENT_ALIASES[event_key]

        try:
            return NotificationEvent(event_key)

        except ValueError:
            return None

    def _get_template_data(self, data: NotificationData) -> dict:
        template_data = {}
        template_data.update(data.template_context or {})
        template_data.update(data.template_data or {})

        if data.title and "title" not in template_data:
            template_data["title"] = data.title
        if data.body and "message" not in template_data:
            template_data["message"] = data.body
        if "body" in template_data and "message" not in template_data:
            template_data["message"] = template_data["body"]

        return template_data

    def _render_content(self, data: NotificationData, channel: str) -> dict | None:
        # Fixed notifications render from event + channel; custom notifications use title/body.
        event = self._get_event(data)
        if event:
            template_func = NOTIFICATION_TEMPLATE_REGISTRY.get(event, {}).get(channel)
            if template_func is None:
                app_logger.error(
                    "Notification template not found for event=%s, channel=%s",
                    event.value,
                    channel,
                )
                return None

            try:
                template_data = self._get_template_data(data)
                parameters = inspect.signature(template_func).parameters.values()
                accepts_extra = any(
                    parameter.kind is inspect.Parameter.VAR_KEYWORD
                    for parameter in parameters
                )
                if not accepts_extra:
                    accepted_names = {
                        parameter.name
                        for parameter in parameters
                        if parameter.kind in (
                            inspect.Parameter.POSITIONAL_OR_KEYWORD,
                            inspect.Parameter.KEYWORD_ONLY,
                        )
                    }
                    template_data = {
                        key: value
                        for key, value in template_data.items()
                        if key in accepted_names
                    }
                return template_func(**template_data)

            except TypeError as e:
                app_logger.error(
                    "Notification template data mismatch for event=%s, channel=%s: %s",
                    event.value,
                    channel,
                    e,
                )
                return None

        if data.title and data.body:
            return {
                "title": data.title,
                "body": data.body
            }

        app_logger.error("Notification title/body or valid event is required")
        return None

    def _save_push_notification(
        self,
        notification_data: NotificationData,
        content: dict,
    ) -> None:
        if not notification_data.account_id:
            return

        metadata = {
            **content.get("data", {}),
            **notification_data.notification_metadata,
            **notification_data.push_payload,
        }
        self.db.add(
            NotificationTable(
                notification_id=Generators.generate_notification_id(),
                account_id=notification_data.account_id,
                type=notification_data.notification_type,
                title=content["title"],
                body=content["body"],
                img_url=notification_data.image_url or content.get("image_url"),
                meta_data=jsonable_encoder(metadata) if metadata else None,
                creator=notification_data.notification_creator,
            )
        )

    def _send_email_notification(self, email_address: str, content: dict) -> bool:
        # EmailManager expects email_address, subject, body.
        return email_manager.send_email(
            email_address=email_address,
            subject=content["title"],
            body=content["body"]
        )

    async def _send_sms_notification(self, phone_number: str, content: dict) -> bool:
        return await sms_manager.send_sms(
            phone_number=phone_number,
            body=content["body"]
        )

    async def _send_push_notification(self, notification_data: NotificationData, content: dict) -> bool:
        # Push first tries live websocket by user_id, then falls back to Firebase by fcm_token.
        payload = {**content.get("data", {}), **notification_data.push_payload}

        if notification_data.account_id:
            is_online = manager.is_online(notification_data.account_id, user_type="USER")

            if is_online:
                await websocket_push_manager.send_push(
                    account_id=notification_data.account_id,
                    subject=content["title"],
                    body=content["body"],
                    payload=payload
                )

                return True

        if not notification_data.fcm_token:
            app_logger.info(
                "Push notification skipped: user is offline and fcm_token was not found"
            )
            return False

        return firebase_push_manager.send_push(
            fcm_token=notification_data.fcm_token,
            title=content["title"],
            body=content["body"],
            payload=payload
        )

    def send_notification(
        self,
        notification_data: NotificationData | dict | None = None,
        **notification_options
    ) -> bool:
        # Accept a NotificationData object/dict or its fields as keyword arguments.
        if notification_data is None:
            notification_data = NotificationData(**notification_options)
        elif isinstance(notification_data, dict):
            notification_data = NotificationData(**notification_data)

        channels = self._get_channels(notification_data)
        if not channels:
            app_logger.info("Notification skipped: no channel selected")
            return False

        queued = False

        for channel in channels:
            content = self._render_content(notification_data, channel)
            if not content:
                continue

            if channel == "push":
                if not notification_data.account_id and not notification_data.fcm_token:
                    app_logger.info(
                        "Push notification skipped: account_id or fcm_token is required"
                    )
                    continue

                if (notification_data.add_push_histort):
                    self._save_push_notification(notification_data, content)
                self.background_tasks.add_task(
                    self._send_push_notification,
                    notification_data,
                    content
                )
                queued = True

            elif channel == "email":
                if not notification_data.email_address:
                    app_logger.info(
                        "Email notification skipped: email_address is required"
                    )
                    continue
                self.background_tasks.add_task(
                    self._send_email_notification,
                    notification_data.email_address,
                    content
                )
                queued = True

            elif channel == "sms":
                if not notification_data.phone_number:
                    app_logger.info(
                        "SMS notification skipped: phone_number is required"
                    )
                    continue
                self.background_tasks.add_task(
                    self._send_sms_notification,
                    notification_data.phone_number,
                    content
                )
                queued = True

        return queued




# ==============================================================================
# ==============================================================================
