# PocketPay-Server/app/integrations/push/push_manager.py

import json

from firebase_admin import messaging
from firebase_admin.exceptions import FirebaseError

from app.core.logger import app_logger
from app.websocket.dispatcher import dispatcher



class FirebasePushManager:
    def add_history(self, account_id: str, subject: str, body: str) -> None:
        # Implement logic to save email history to database or log
        pass

    def send_push(
        self,
        fcm_token: str,
        title: str,
        body: str,
        payload: dict,
    ):
        """Internal notification sender."""

        try:
            message_data = {
                key: value if isinstance(value, str) else json.dumps(value)
                for key, value in payload.items()
            }
            message = messaging.Message(
                notification=messaging.Notification(
                    title=title,
                    body=body,
                ),
                data=message_data,
                token=fcm_token,
            )

            response = messaging.send(message)

            app_logger.info(f"Push notification sent successfully: {response}")
            return response

        except messaging.UnregisteredError:
            app_logger.warning("FCM token is unregistered. Token should be deactivated.")
            return None

        except FirebaseError as exc:
            app_logger.error(f"Firebase notification error: {exc}")
            return None

        except Exception as exc:
            app_logger.exception(f"Unexpected notification error: {exc}")
            return None


class WebsocketPushManager():
    def add_history(self, account_id: str, subject: str, body: str) -> None:
        # Implement logic to save email history to database or log
        pass

    async def send_push(
        self,
        account_id: str,
        subject: str,
        body: str,
        payload: dict,
    ) -> bool:
        app_logger.info("Notification send started: account_id=%s", account_id)

        await dispatcher.send_to_user(
            account_id,
            event="notification.new",
            data={"title": subject, "body": body, "payload": payload},
        )
        app_logger.info(
            "Notification delivered through WebSocket: account_id=%s",
            account_id,
        )

        return True


firebase_push_manager = FirebasePushManager()
websocket_push_manager = WebsocketPushManager()
