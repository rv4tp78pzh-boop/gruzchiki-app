import enum
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base


class OrderStatus(str, enum.Enum):
    new = "new"
    matching = "matching"
    accepted = "accepted"
    in_progress = "in_progress"
    done = "done"
    cancelled = "cancelled"


class OfferResponse(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    declined = "declined"
    expired = "expired"


class ServiceType(str, enum.Enum):
    standard = "standard"
    takelazh = "takelazh"
    truck_unload = "truck_unload"
    evening = "evening"


class TransactionType(str, enum.Enum):
    payment = "payment"      # клиент оплатил заказ
    commission = "commission"  # комиссия платформы
    payout = "payout"        # выплата исполнителю
    refund = "refund"        # возврат клиенту


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    orders: Mapped[list["Order"]] = relationship(back_populates="client")


class Executor(Base):
    __tablename__ = "executors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    photo_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    rating: Mapped[float] = mapped_column(Numeric(3, 2), default=5.0, server_default="5.0")
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    balance: Mapped[float] = mapped_column(Numeric(12, 2), default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    orders: Mapped[list["Order"]] = relationship(back_populates="executor")
    offers: Mapped[list["OrderOffer"]] = relationship(back_populates="executor")
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="executor")


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    executor_id: Mapped[int | None] = mapped_column(ForeignKey("executors.id"), nullable=True)

    from_address: Mapped[str] = mapped_column(String(500), nullable=False)
    to_address: Mapped[str] = mapped_column(String(500), nullable=False)
    from_lat: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    from_lon: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    to_lat: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    to_lon: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)

    workers_count: Mapped[int] = mapped_column(Integer, nullable=False)
    hours: Mapped[float] = mapped_column(Numeric(4, 1), nullable=False)
    floor: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    has_elevator: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    service_type: Mapped[ServiceType] = mapped_column(
        SAEnum(ServiceType, name="service_type"), default=ServiceType.standard, server_default=ServiceType.standard.value
    )
    extra_transport: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    extra_rohlya: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    extra_telezhka: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[OrderStatus] = mapped_column(
        SAEnum(OrderStatus, name="order_status"), default=OrderStatus.new, server_default=OrderStatus.new.value
    )

    price: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    commission: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    client: Mapped["User"] = relationship(back_populates="orders")
    executor: Mapped["Executor | None"] = relationship(back_populates="orders")
    offers: Mapped[list["OrderOffer"]] = relationship(back_populates="order")
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="order")


class OrderOffer(Base):
    __tablename__ = "order_offers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    executor_id: Mapped[int] = mapped_column(ForeignKey("executors.id"), nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    response: Mapped[OfferResponse] = mapped_column(
        SAEnum(OfferResponse, name="offer_response"),
        default=OfferResponse.pending,
        server_default=OfferResponse.pending.value,
    )
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    order: Mapped["Order"] = relationship(back_populates="offers")
    executor: Mapped["Executor"] = relationship(back_populates="offers")


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    executor_id: Mapped[int | None] = mapped_column(ForeignKey("executors.id"), nullable=True)
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"), nullable=True)
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    type: Mapped[TransactionType] = mapped_column(SAEnum(TransactionType, name="transaction_type"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    executor: Mapped["Executor | None"] = relationship(back_populates="transactions")
    order: Mapped["Order | None"] = relationship(back_populates="transactions")


class PaymentProvider(str, enum.Enum):
    payme = "payme"
    click = "click"


class GatewayPaymentState(int, enum.Enum):
    created = 1
    performed = 2
    cancelled_before_perform = -1
    cancelled_after_perform = -2


class GatewayPayment(Base):
    """Служебная таблица для протоколов Payme/Click (хранит внешний transaction_id и state),
    отдельно от ledger-таблицы transactions."""

    __tablename__ = "gateway_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    provider: Mapped[PaymentProvider] = mapped_column(SAEnum(PaymentProvider, name="payment_provider"), nullable=False)
    provider_transaction_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    state: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    performed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
