"""Таблицы SQLite и первоначальная загрузка объявлений."""
import csv
from pathlib import Path

from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

ROOT = Path(__file__).resolve().parent.parent
engine = create_engine("sqlite:///" + str(ROOT / "rent.db"))


class Base(DeclarativeBase):
    pass


class Apartment(Base):
    __tablename__ = "apartments"

    id: Mapped[int] = mapped_column(primary_key=True)
    district: Mapped[str] = mapped_column(index=True)
    rooms: Mapped[int]
    area_m2: Mapped[int]
    floor: Mapped[int]
    floors_total: Mapped[int]
    metro_min: Mapped[int]
    renovation: Mapped[str]
    furnished: Mapped[int]
    balcony: Mapped[int]
    rent_rub: Mapped[int]


class Calculation(Base):
    __tablename__ = "calculations"

    id: Mapped[int] = mapped_column(primary_key=True)
    created: Mapped[str]
    district: Mapped[str]
    rooms: Mapped[int]
    area_m2: Mapped[int]
    metro_min: Mapped[int]
    renovation: Mapped[str]
    rent_rub: Mapped[int]
    estimate: Mapped[float]
    count: Mapped[int]


def initialize(db_engine=engine):
    Base.metadata.create_all(db_engine)
    with Session(db_engine) as db:
        if db.scalar(select(func.count(Apartment.id))):
            return

        with (ROOT / "data/rent.csv").open(encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                for key in row:
                    if key not in ("district", "renovation"):
                        row[key] = int(row[key])
                db.add(Apartment(**row))
        db.commit()


def get_session():
    with Session(engine) as db:
        yield db
