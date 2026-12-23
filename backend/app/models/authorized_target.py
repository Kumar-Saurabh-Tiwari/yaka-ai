from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk


class AuthorizedTarget(Base, TimestampMixin):
    __tablename__ = "authorized_targets"

    id: Mapped[str] = uuid_pk()
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    locator: Mapped[str] = mapped_column(Text())
    authorization_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    owner_reference: Mapped[str] = mapped_column(String(255))
    scope: Mapped[str] = mapped_column(Text(), default="{}")

    project: Mapped["Project"] = relationship()
