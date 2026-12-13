from enum import Enum as PyEnum


class AdminRole(str, PyEnum):
    SUPER_ADMIN = "super_admin"
    MODERATOR = "moderator"
    VIEWER = "viewer"