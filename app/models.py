from datetime import datetime
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


class Regielijst(Base):
    __tablename__ = "regielijsten"

    id: Mapped[int] = mapped_column(primary_key=True)
    regiecode: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    werkadres: Mapped[str] = mapped_column(String(255))
    klein_materiaal: Mapped[float] = mapped_column(Float, default=0)
    export_email: Mapped[str] = mapped_column(String(255), default="")
    status: Mapped[str] = mapped_column(String(30), default="Nieuw")
    handtekening_data: Mapped[str] = mapped_column(Text, default="")
    aangemaakt_op: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    medewerkers: Mapped[list["Medewerkerregel"]] = relationship(
        back_populates="regielijst", cascade="all, delete-orphan", lazy="selectin"
    )
    materialen: Mapped[list["Materiaalregel"]] = relationship(
        back_populates="regielijst", cascade="all, delete-orphan", lazy="selectin"
    )


class Medewerkerregel(Base):
    __tablename__ = "medewerkerregels"

    id: Mapped[int] = mapped_column(primary_key=True)
    regielijst_id: Mapped[int] = mapped_column(ForeignKey("regielijsten.id", ondelete="CASCADE"))
    volgnummer: Mapped[int] = mapped_column(Integer)
    naam: Mapped[str] = mapped_column(String(120))
    uren: Mapped[float] = mapped_column(Float)

    regielijst: Mapped[Regielijst] = relationship(back_populates="medewerkers")


class Materiaalregel(Base):
    __tablename__ = "materiaalregels"

    id: Mapped[int] = mapped_column(primary_key=True)
    regielijst_id: Mapped[int] = mapped_column(ForeignKey("regielijsten.id", ondelete="CASCADE"))
    excel_rij: Mapped[int] = mapped_column(Integer)
    naam: Mapped[str] = mapped_column(String(160))
    aantal: Mapped[float] = mapped_column(Float)

    regielijst: Mapped[Regielijst] = relationship(back_populates="materialen")
