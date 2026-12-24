"""Facts that only some datasets know: how orders were delivered and how leads were won."""

from datetime import date, datetime

from sqlalchemy.orm import Mapped, mapped_column

from intel_lab.db.base import Base
from intel_lab.models.warehouse import Amount


class FactDelivery(Base):
    """One delivered order."""

    __tablename__ = "fact_deliveries"

    dataset_key: Mapped[str] = mapped_column(primary_key=True)
    order_ref: Mapped[str] = mapped_column(primary_key=True)
    region: Mapped[str | None]
    ordered_at: Mapped[datetime]
    shipped_at: Mapped[datetime | None]
    delivered_at: Mapped[datetime | None]
    promised_on: Mapped[date]
    goods_amount: Mapped[Amount]
    freight_amount: Mapped[Amount]
    review_score: Mapped[int | None]


class FactLead(Base):
    """One possible seller, from the first contact to what they sold later."""

    __tablename__ = "fact_leads"

    dataset_key: Mapped[str] = mapped_column(primary_key=True)
    lead_ref: Mapped[str] = mapped_column(primary_key=True)
    source: Mapped[str]
    contacted_on: Mapped[date]
    won_at: Mapped[datetime | None]
    first_sale_at: Mapped[datetime | None]
    sales_amount: Mapped[Amount]
