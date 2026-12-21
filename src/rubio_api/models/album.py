from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from rubio_api.database import Base

if TYPE_CHECKING:
    from rubio_api.models.event import Event
    from rubio_api.models.picture import Picture


class Album(Base):
    __tablename__ = "albums"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"))

    event: Mapped[Event] = relationship(back_populates="albums")

    pictures: Mapped[list[Picture]] = relationship(
        back_populates="album", cascade="all, delete-orphan", passive_deletes=True
    )
