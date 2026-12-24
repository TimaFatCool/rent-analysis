from contextlib import asynccontextmanager
from datetime import datetime

import requests
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session

from .analysis import Offer, Parameters, RentAnalyzer
from .currency import CurrencyService
from .database import Calculation, ROOT, get_session, initialize


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize()
    yield


app = FastAPI(title="Метр • Аренда", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
currency = CurrencyService()


@app.get("/")
def home():
    return FileResponse(ROOT / "static/index.html")


@app.post("/api/estimate")
def estimate(offer: Offer, db: Session = Depends(get_session)):
    return RentAnalyzer(db).evaluate(offer)


@app.post("/api/districts")
def districts(params: Parameters, db: Session = Depends(get_session)):
    return RentAnalyzer(db).districts(params)


@app.post("/api/history", status_code=201)
def save(offer: Offer, db: Session = Depends(get_session)):
    result = RentAnalyzer(db).evaluate(offer)
    if result["estimate"] is None:
        raise HTTPException(422, "Слишком мало аналогов")

    record = Calculation(
        **offer.model_dump(),
        created=datetime.now().strftime("%d.%m.%Y %H:%M"),
        estimate=result["estimate"],
        count=result["count"],
    )
    db.add(record)
    db.commit()
    return {"id": record.id}


@app.get("/api/history")
def history(db: Session = Depends(get_session)):
    return db.scalars(select(Calculation).order_by(Calculation.id.desc())).all()


@app.delete("/api/history/{record_id}")
def remove(record_id: int, db: Session = Depends(get_session)):
    record = db.get(Calculation, record_id)
    if record is None:
        raise HTTPException(404, "Запись не найдена")
    db.delete(record)
    db.commit()
    return {"deleted": record_id}


@app.get("/api/rates")
def rates():
    try:
        return currency.rates()
    except (requests.RequestException, ValueError, KeyError, TypeError, ArithmeticError):
        raise HTTPException(503, "Курсы временно недоступны. Оценка в рублях работает.")
