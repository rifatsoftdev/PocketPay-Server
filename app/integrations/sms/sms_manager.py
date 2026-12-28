# PocketPay-Server/app/integrations/sms/sms_manager.py

import httpx

from app.constants import String
from app.core.logger import app_logger



class SMSManager:
    async def send_sms(self, phone_number: str, body: str) -> bool:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(
                    String.SMS_URL,
                    json={"phone_number": phone_number, "message": body},
                )
                response.raise_for_status()

            app_logger.info("SMS accepted by provider")
            return True
        except httpx.HTTPError:
            app_logger.exception("SMS delivery request failed")
            return False


sms_manager = SMSManager()
