from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.mixins import TimestampMixin


class Officer(TimestampMixin, Base):
    __tablename__ = "officers"

    officer_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), unique=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.branch_id"))
    full_name: Mapped[str] = mapped_column(String(200))
    specialisation: Mapped[str] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
