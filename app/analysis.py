"""Сравнение квартир с одинаковым числом комнат и ремонтом."""
from statistics import median, quantiles
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import Apartment

District = Literal["Южный", "Северный", "Западный", "Восточный", "Центральный", "Набережный"]
Renovation = Literal["простой", "стандартный", "улучшенный"]
MIN_PEERS = 10


class Parameters(BaseModel):
    rooms: int = Field(ge=0, le=3)
    area_m2: int = Field(ge=10, le=300)
    metro_min: int = Field(ge=0, le=90)
    renovation: Renovation


class Offer(Parameters):
    district: District
    rent_rub: int = Field(ge=1, le=1000000)


class RentAnalyzer:
    def __init__(self, db: Session):
        self.db = db

    def similar(self, params: Parameters, district=None):
        # Умножаем на 100, чтобы не терять квартиры на границе 15%.
        query = select(Apartment).where(
            Apartment.rooms == params.rooms,
            Apartment.renovation == params.renovation,
            (Apartment.area_m2 * 100).between(
                params.area_m2 * 85, params.area_m2 * 115
            ),
            Apartment.metro_min.between(params.metro_min - 7, params.metro_min + 7),
        )
        if district:
            query = query.where(Apartment.district == district)
        return self.db.scalars(query.order_by(Apartment.rent_rub, Apartment.id)).all()

    def districts(self, params: Parameters):
        groups = {}
        for apartment in self.similar(params):
            groups.setdefault(apartment.district, []).append(apartment.rent_rub)
        names = self.db.scalars(select(Apartment.district).distinct().order_by(Apartment.district))
        result = []
        for name in names:
            prices = groups.get(name, [])
            result.append({
                "district": name,
                "count": len(prices),
                "estimate": median(prices) if len(prices) >= MIN_PEERS else None,
            })
        return sorted(result, key=lambda item: item["estimate"] or float("inf"))

    def evaluate(self, offer: Offer):
        peers = self.similar(offer, offer.district)
        result = {"count": len(peers), "estimate": None}
        if len(peers) < MIN_PEERS:
            return result

        prices = [item.rent_rub for item in peers]
        center = median(prices)
        low, _, high = quantiles(prices, n=4, method="inclusive")
        difference = offer.rent_rub - center
        result.update(
            estimate=center,
            low=low,
            high=high,
            difference=difference,
            percent=round(100 * difference / center, 1),
            warning=difference * 100 > 15 * center,
            peers=[{
                "id": item.id,
                "area": item.area_m2,
                "floor": item.floor,
                "floors": item.floors_total,
                "metro": item.metro_min,
                "price": item.rent_rub,
            } for item in peers],
        )
        return result
