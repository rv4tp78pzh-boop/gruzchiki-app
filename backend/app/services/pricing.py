from app.config import settings
from app.models import ServiceType
from app.schemas import PriceCalcOut

# база покрывает первый час; каждый следующий час — по тарифу extra_hour
TARIFFS = {
    ServiceType.standard: {1: 120_000, 2: 240_000, "extra_hour": 110_000},
    ServiceType.takelazh: {2: 560_000, "extra_hour": 280_000},
    ServiceType.truck_unload: {1: 150_000, 2: 300_000, "extra_hour": 140_000},
    ServiceType.evening: {1: 140_000, 2: 280_000, "extra_hour": 130_000},
}

EXTRA_PRICES = {
    "extra_transport": 112_000,
    "extra_rohlya": 75_000,
    "extra_telezhka": 50_000,
}


def calculate_price(
    service_type: ServiceType,
    workers_count: int,
    hours: float,
    extra_transport: bool = False,
    extra_rohlya: bool = False,
    extra_telezhka: bool = False,
) -> PriceCalcOut:
    """Расчёт стоимости по тарифной таблице услуги:
    base (1-й час) + доп.часы * ставка доп.часа + сумма выбранных доп. услуг.
    Комиссия платформы (15%) не показывается клиенту, входит в итог.
    """
    tariff = TARIFFS[service_type]
    if workers_count not in tariff:
        allowed = sorted(k for k in tariff if isinstance(k, int))
        raise ValueError(f"Для услуги '{service_type.value}' доступно грузчиков: {allowed}")

    base = tariff[workers_count]
    extra_hours = max(0, hours - 1)
    hours_cost = extra_hours * tariff["extra_hour"]

    extras_cost = 0
    if extra_transport:
        extras_cost += EXTRA_PRICES["extra_transport"]
    if extra_rohlya:
        extras_cost += EXTRA_PRICES["extra_rohlya"]
    if extra_telezhka:
        extras_cost += EXTRA_PRICES["extra_telezhka"]

    total = base + hours_cost + extras_cost
    commission = round(total * settings.commission_rate, 2)
    executor_payout = round(total - commission, 2)

    return PriceCalcOut(
        base=float(base),
        hours_cost=float(hours_cost),
        extras_cost=float(extras_cost),
        total=float(total),
        commission=commission,
        executor_payout=executor_payout,
    )
