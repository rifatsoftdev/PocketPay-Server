
class OTPError(Exception):
    """Base OTP exception."""


class OTPExpired(OTPError):
    pass


class OTPInvalid(OTPError):
    def __init__(self, attempts: int, retry_after: int):
        self.attempts = attempts
        self.retry_after = retry_after
        super().__init__("Invalid OTP")


class OTPLocked(OTPError):
    def __init__(self, retry_after: int):
        self.retry_after = retry_after
        super().__init__("Please wait before trying again")


class OTPBlocked(OTPError):
    def __init__(self, retry_after: int):
        self.retry_after = retry_after
        super().__init__("Maximum OTP attempts exceeded")


class OTPResendCooldown(OTPError):
    def __init__(self, retry_after: int):
        self.retry_after = retry_after
        super().__init__("Please wait before requesting another OTP")
