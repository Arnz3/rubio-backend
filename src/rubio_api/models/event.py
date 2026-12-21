from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from rubio_api.database import Base

if TYPE_CHECKING:
    from rubio_api.models.album import Album
    from rubio_api.models.organization import Organization


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    organizer_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"))
    start: Mapped[datetime | None]
    end: Mapped[datetime | None]

    organizer: Mapped[Organization] = relationship(back_populates="events")

    albums: Mapped[list[Album]] = relationship(
        back_populates="event", cascade="all, delete-orphan", passive_deletes=True
    )
