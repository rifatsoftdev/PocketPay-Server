# PocketPay-Server/app/core/firebase/firebase.py

import firebase_admin

from firebase_admin import credentials

from app.constants import ENV
from app.core.logger import app_logger



def initialize_firebase():
    try:
        firebase_admin.get_app()
        app_logger.info("Firebase already initialized.")
        return

    except ValueError:
        pass

    cred = credentials.Certificate(
        ENV.GOOGLE_FIREBASE_CREDENTIALS_PATH
    )

    firebase_admin.initialize_app(cred)

    app_logger.info("Firebase initialized successfully.")
