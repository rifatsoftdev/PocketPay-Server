import json
import smtplib
from email.mime.text import MIMEText
from enum import Enum
from uuid import uuid4

import firebase_admin
from firebase_admin import credentials, messaging
from firebase_admin._messaging_utils import UnregisteredError
from firebase_admin.exceptions import FirebaseError
from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from app.constants import ENV
from app.core.logger import app_logger
from app.enums import NotificationCreator, NotificationType
from app.models import AccountTable, NotificationTable, SessionTable
from app.templates.notification_template import NotificationTemplate
from app.websocket.events import WebSocketEvent
from app.websocket.manager import manager


class NotificationData:
    def __init__(
        self,
        user_id: str = None,
        title: str = None,
        body: str = None,
        noty_type: str = "default",
        target_id: str = None,
        type: str = None,
        data: dict = None,
        template: str = None,
        context: dict = None,
        image_url: str = None,
        priority: str = "normal",
        short_body: str = None,
        push: bool = True,
        email: bool = True,
        sms: bool = True,
        persist: bool = True,
        creator: NotificationCreator = NotificationCreator.SYSTEM,
        metadata: dict = None,
    ):
        self.user_id = str(user_id or target_id) if (user_id or target_id) else None
        self.title = title or "Notification"
        self.body = body or short_body or ""
        self.noty_type = self._stringify(type or noty_type)
        self.data = data or {}
        self.template = self._stringify(template) if template else None
        self.context = context or {}
        self.image_url = image_url
        self.priority = priority
        self.push = push
        self.email = email
        self.sms = sms
        self.persist = persist
        self.creator = creator
        self.metadata = metadata or {}

    @staticmethod
    def _stringify(value) -> str:
        if value is None:
            return ""
        if isinstance(value, Enum):
            return str(value.value)
        return str(value)

    def render(self) -> dict:
        if self.template:
            return NotificationTemplate.resolve(
                template=self.template,
                context=self.context,
                title=self.title,
                body=self.body,
            )
        return NotificationTemplate.fallback(title=self.title, body=self.body)


class NotificationServices:
    def __init__(self, db: Session, background_tasks: BackgroundTasks = None):
        self.db = db
        self.background_tasks = background_tasks
        self._firebase_ready = bool(firebase_admin._apps)
        self._firebase_checked = self._firebase_ready

    def _ensure_firebase(self) -> bool:
        if self._firebase_checked:
            return self._firebase_ready
        self._firebase_checked = True
        try:
            credential_data = ENV.POCKETPAY_ADMINSDK
            if isinstance(credential_data, str):
                credential_data = json.loads(credential_data)
            if not credential_data:
                app_logger.warning("Firebase notification delivery skipped: credentials are not configured")
                return False
            firebase_admin.initialize_app(credentials.Certificate(credential_data))
            self._firebase_ready = True
        except Exception as exc:
            app_logger.exception("Firebase notification setup failed")
            self._firebase_ready = False
        return self._firebase_ready

    def send_by_push(self, fcm_token: str, data: NotificationData, content: dict = None) -> bool:
        if not self._ensure_firebase():
            return False
        try:
            push_content = content or data.render()["push"]
            payload = {
                "type": data.noty_type,
                "noty_type": data.noty_type,
                "title": push_content["title"],
                "body": push_content["body"],
                "img_url": data.image_url or "",
                **data.data,
            }
            message = messaging.Message(
                notification=messaging.Notification(
                    title=push_content["title"],
                    body=push_content["body"],
                    image=data.image_url,
                ),
                data={key: NotificationData._stringify(value) for key, value in payload.items()},
                token=fcm_token,
            )
            sent = bool(messaging.send(message))
            app_logger.debug("Push notification delivery completed: success=%s", sent)
            return sent
        except UnregisteredError:
            app_logger.warning("Push notification token is unregistered")
        except FirebaseError as exc:
            app_logger.exception("Firebase push notification failed")
        except Exception as exc:
            app_logger.exception("Push notification delivery failed")
        return False

    def send_by_email(self, to_email: str, data: NotificationData, content: dict = None) -> bool:
        email_address = ENV.SMTP_EMAIL_ADDRESS
        email_password = ENV.SMTP_EMAIL_PASSWORD
        if not email_address or not email_password:
            return False
        email_content = content or data.render()["email"]
        msg = MIMEText(email_content["body"], "html")
        msg["Subject"] = email_content["title"]
        msg["From"] = email_address
        msg["To"] = to_email
        try:
            with smtplib.SMTP(ENV.SMTP_SERVER, ENV.SMTP_PORT) as server:
                server.starttls()
                server.login(email_address, email_password)
                server.sendmail(email_address, to_email, msg.as_string())
            app_logger.debug("Email notification delivery completed")
            return True
        except Exception as exc:
            app_logger.exception("Email notification delivery failed")
            return False

    def send_by_sms(self, phone_number: str, data: NotificationData, content: dict = None) -> bool:
        sms_content = content or data.render()["sms"]
        app_logger.info("SMS notification handler invoked (delivery is simulated)")
        return True

    def send_notification(self, data: NotificationData) -> bool:
        """Save an in-app notification and queue online push/offline email delivery."""
        if not data.user_id:
            app_logger.warning("Notification skipped: recipient account_id is missing")
            return False

        user = self.db.query(AccountTable).filter(
            AccountTable.account_id == data.user_id
        ).first()
        if not user:
            # Admin IDs and deleted accounts do not have a NotificationTable recipient.
            app_logger.debug("Notification skipped: recipient account was not found")
            return False

        content = data.render()
        notification_id = str(uuid4())
        if data.persist:
            try:
                notification_type = NotificationType(data.noty_type)
            except ValueError:
                notification_type = NotificationType.DEFAULT

            notification = NotificationTable(
                notification_id=notification_id,
                account_id=user.account_id,
                type=notification_type,
                title=content["database"]["title"],
                body=content["database"]["body"],
                img_url=data.image_url,
                meta_data={**data.metadata, **data.data},
                creator=data.creator,
            )
            self.db.add(notification)
            self.db.flush()

        sessions = self.db.query(SessionTable).filter(
            SessionTable.account_id == user.account_id,
            SessionTable.is_login.is_(True),
        ).all()
        fcm_tokens = list({session.fcm_token for session in sessions if session.fcm_token})
        is_online = manager.is_online(user.account_id, user_type="USER")

        if self.background_tasks:
            self.background_tasks.add_task(
                self._deliver,
                account_id=user.account_id,
                email_address=user.email_address,
                phone_number=user.phone_number,
                fcm_tokens=fcm_tokens,
                is_online=is_online,
                data=data,
                content=content,
                notification_id=notification_id,
            )
            app_logger.debug(
                "Notification queued: account_id=%s push=%s email=%s sms=%s persisted=%s",
                user.account_id,
                data.push,
                data.email,
                data.sms,
                data.persist,
            )
        else:
            app_logger.debug("Notification persisted without background delivery: account_id=%s", user.account_id)
        return True

    async def _deliver(
        self,
        account_id: str,
        email_address: str,
        phone_number: str,
        fcm_tokens: list[str],
        is_online: bool,
        data: NotificationData,
        content: dict,
        notification_id: str,
    ) -> None:
        delivered = False
        if is_online and data.push:
            sent_count = await manager.send_to_user(
                account_id,
                {
                    "event": WebSocketEvent.NOTIFICATION.value,
                    "data": {
                        "notification_id": notification_id,
                        "type": data.noty_type,
                        "title": content["push"]["title"],
                        "body": content["push"]["body"],
                        "img_url": data.image_url,
                        **data.data,
                    },
                },
            )
            delivered = sent_count > 0
            for token in fcm_tokens:
                delivered = self.send_by_push(token, data, content["push"]) or delivered

        if not is_online and email_address:
            delivered = self.send_by_email(email_address, data, content["email"])

        # If an online connection went stale during delivery, fall back to email.
        if is_online and data.push and not delivered and email_address:
            self.send_by_email(email_address, data, content["email"])
        app_logger.debug("Notification delivery completed: account_id=%s delivered=%s", account_id, delivered)
