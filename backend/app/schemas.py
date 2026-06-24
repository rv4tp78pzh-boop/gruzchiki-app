from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models import OfferResponse, OrderStatus, ServiceType, TransactionType


# ---------- Users ----------
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    tg_id: int
    name: str
    phone: str | None
    created_at: datetime


# ---------- Executors ----------
class ExecutorRegisterIn(BaseModel):
    tg_id: int
    name: str
    phone: str
    photo_file_id: str | None = None


class ExecutorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    tg_id: int
    name: str
    phone: str | None
    rating: float
    is_verified: bool
    is_active: bool
    balance: float
    created_at: datetime


class ExecutorStatusIn(BaseModel):
    is_active: bool


class OfferRespondIn(BaseModel):
    executor_tg_id: int
    response: str  # "accepted" | "declined"


class EarningsOut(BaseModel):
    balance: float
    transactions: list["TransactionOut"]


# ---------- Pricing ----------
class PriceCalcIn(BaseModel):
    service_type: ServiceType
    workers_count: int
    hours: float
    extra_transport: bool = False
    extra_rohlya: bool = False
    extra_telezhka: bool = False


class PriceCalcOut(BaseModel):
    base: float
    hours_cost: float
    extras_cost: float
    total: float
    commission: float
    executor_payout: float


# ---------- Orders ----------
class OrderCreateIn(BaseModel):
    tg_id: int
    client_name: str
    client_phone: str | None = None
    from_address: str
    to_address: str
    from_lat: float | None = None
    from_lon: float | None = None
    to_lat: float | None = None
    to_lon: float | None = None
    service_type: ServiceType
    workers_count: int
    hours: float
    extra_transport: bool = False
    extra_rohlya: bool = False
    extra_telezhka: bool = False
    comment: str | None = None
    scheduled_at: datetime


class OrderOfferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    order_id: int
    executor_id: int
    sent_at: datetime
    response: OfferResponse
    responded_at: datetime | None


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    executor_id: int | None
    from_address: str
    to_address: str
    service_type: ServiceType
    workers_count: int
    hours: float
    extra_transport: bool
    extra_rohlya: bool
    extra_telezhka: bool
    comment: str | None
    scheduled_at: datetime
    status: OrderStatus
    price: float
    commission: float
    created_at: datetime


class OrderStatusUpdateIn(BaseModel):
    executor_tg_id: int
    status: str  # "in_progress" | "on_site" | "done"


# ---------- Transactions ----------
class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    executor_id: int | None
    order_id: int | None
    amount: float
    type: TransactionType
    created_at: datetime
