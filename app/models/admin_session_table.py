# from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey
# from sqlalchemy.orm import relationship, synonym

# from app.core.database import Base
# from app.utils import utcnow


# class AdminSessionTable(Base):
#     __tablename__ = "admin_sessions"

#     admin_id = Column(
#         String,
#         ForeignKey("admin_list.admin_id"),
#         primary_key=True,
#         index=True
#     )

#     session_id = Column(String, unique=True, index=True)

#     access_token_hash = Column(String, nullable=True)
#     refresh_token_hash = Column(String, nullable=True)
#     fcm_token = Column(String, nullable=True)

#     device_uuid = Column(String, nullable=True)
#     device_id = Column(String, nullable=True)

#     device_type = Column(String, nullable=True)
#     device_name = Column(String, nullable=True)

#     last_ip_address = Column(String, nullable=True)

#     is_login = Column(Boolean, default=False, nullable=False)
#     is_active = synonym("is_login")
    
#     last_seen_at = Column(DateTime(timezone=True), default=utcnow)

#     login_at = Column(DateTime(timezone=True), default=utcnow)
#     logout_at = Column(DateTime(timezone=True), onupdate=utcnow, nullable=True)

#     # Relationship
#     admin = relationship(
#         "AdminTable",
#         back_populates="login_sessions"
#     )
