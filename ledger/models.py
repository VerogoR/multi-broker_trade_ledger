from dataclasses import dataclass
from datetime import datetime


@dataclass
class Trade:
    broker: str
    source_row: int
    source_file: str
    executed_at_utc: datetime
    ticker: str
    side: str
    quantity: float
    price: float
    currency: str
    fee: float
    raw: str
    fx_rate: float = 1.0
    fx_date: str = ""
    price_usd: float = 0.0
    fee_usd: float = 0.0

    @property
    def trade_id(self) -> str:
        return f"{self.broker}-{self.source_row}"


@dataclass
class Anomaly:
    source_file: str
    source_row: int
    reason: str
    raw: str
