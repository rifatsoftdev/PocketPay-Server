# PocketPay-Server/app/enums/kyc_enum.py

from enum import Enum as PyEnum



class DocumentType(str, PyEnum):
    NATIONAL_ID = "national_id"
    PASSPORT = "passport"
    DRIVING_LICENSE = "driving_license"
    BIRTH_CERTIFICATE = "birth_certificate"
