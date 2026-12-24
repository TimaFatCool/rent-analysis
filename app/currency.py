"""Запрашиваем только курсы. Адрес и параметры квартиры не передаются."""
from datetime import date
from math import isfinite
from time import monotonic

import requests

URL = "https://www.cbr-xml-daily.ru/daily_json.js"


class CurrencyService:
    def __init__(self):
        self.cached = None
        self.expires = 0

    def rates(self):
        if monotonic() < self.expires:
            return self.cached
        response = requests.get(URL, timeout=4)
        response.raise_for_status()
        data = response.json()
        rates = {}
        for code in ("USD", "EUR"):
            item = data["Valute"][code]
            value = float(item["Value"]) / int(item["Nominal"])
            if not isfinite(value) or value <= 0:
                raise ValueError("Некорректный курс")
            rates[code] = value
        self.cached = {
            "date": date.fromisoformat(data["Date"][:10]).strftime("%d.%m.%Y"),
            "rates": rates,
        }
        self.expires = monotonic() + 3600
        return self.cached
