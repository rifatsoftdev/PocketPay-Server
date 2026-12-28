# PocketPay-Server/app/integrations/sms/telegram/client.py

import httpx

from app.constants import ENV



class TelegramClient:
    def __init__(self):
        self.base_url = (
            f"https://api.telegram.org/bot"
            f"{ENV.TELEGRAM_BOT_TOKEN}"
        )

    async def send_message(self, chat_id: str, message: str):
        url = f"{self.base_url}/sendMessage"

        payload = {
            "chat_id": chat_id,
            "text": message
        }

        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()

            data = response.json()

            if not data.get("ok"):
                raise Exception("Telegram message delivery failed")

            return data["result"]


if __name__ == "__main__":
    import asyncio

    async def main():
        telegram_client = TelegramClient()
        chat_id = "5491367100"
        message = "Your OTP is 123456. Please use this code to verify your account. Expires in 5 minutes."
        result = await telegram_client.send_message(chat_id, message)
        print(result)

    asyncio.run(main())

    # 