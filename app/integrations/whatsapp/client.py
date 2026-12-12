
import httpx


# EAAVZC1rrOuGoBTBhBcActJpPM0faarIV3zKQIsqtjJgdQhDbwmFCxIY9LwKlZASAzPTfOZCg5pFZBXNvQPuJC3V8rYlOdv3CMBHfZBnTZBVJHh5GLCFoxzkeLTc0GTZAKyJXAPhHbseNZCr72t9nHqR7yKNXeoTXN0yBOK0R58EU6jhAq0SuvrctcZA0wQpG10QZDZD


ACCESS_TOKEN = "YOUR_ACCESS_TOKEN"
PHONE_NUMBER_ID = "YOUR_PHONE_NUMBER_ID"

async def test_whatsapp():

    url = (
        f"https://graph.facebook.com/v27.0/"
        f"{PHONE_NUMBER_ID}/messages"
    )

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": "8801XXXXXXXXX",
        "type": "template",
        "template": {
            "name": "hello_world",
            "language": {
                "code": "en_US"
            }
        }
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(
            url,
            headers=headers,
            json=payload
        )

        print(response.status_code)
        print(response.json())