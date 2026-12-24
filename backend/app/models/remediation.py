from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, uuid_pk


class Remediation(Base, TimestampMixin):
    __tablename__ = "remediations"

    id: Mapped[str] = uuid_pk()
    finding_id: Mapped[str] = mapped_column(ForeignKey("findings.id", ondelete="CASCADE"), index=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    root_cause: Mapped[str] = mapped_column(Text())
    original_code: Mapped[str] = mapped_column(Text(), default="")
    suggested_code: Mapped[str] = mapped_column(Text())
    rationale: Mapped[str] = mapped_column(Text())
    status: Mapped[str] = mapped_column(String(32), default="pending_approval", index=True)
