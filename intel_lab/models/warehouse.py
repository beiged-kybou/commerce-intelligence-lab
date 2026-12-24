"""Star schema. Each class says what one row stands for (its grain).

The two tables of order lines declare no foreign keys: checking a million rows one by one
is slow, and the joins in ``build.sql`` already guarantee the links. A test verifies them.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from sqlalchemy import BigInteger, ForeignKey, Identity, Index, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from intel_lab.db.base import Base

# Four decimals, because some sources price goods in fractions of a penny.
Amount = Annotated[Decimal, mapped_column(Numeric(16, 4))]
DatasetKey = Annotated[str, mapped_column(ForeignKey("datasets.key"))]
SurrogateKey = Annotated[int, mapped_column(BigInteger, Identity(), primary_key=True)]


class StagingOrderLine(Base):
    """One line of the source file, kept even when the rules leave it out."""

    __tablename__ = "staging_order_lines"

    dataset_key: Mapped[str] = mapped_column(primary_key=True)
    line_number: Mapped[int] = mapped_column(primary_key=True)
    order_ref: Mapped[str]
    ordered_at: Mapped[datetime]
    order_date: Mapped[date]
    customer_ref: Mapped[str | None]
    sku: Mapped[str]
    description: Mapped[str | None]
    country: Mapped[str | None]
    quantity: Mapped[int]
    unit_price: Mapped[Amount]
    discount: Mapped[Amount]
    is_return: Mapped[bool]
    excluded_because: Mapped[str | None]


class DimDate(Base):
    """One calendar day."""

    __tablename__ = "dim_date"

    day: Mapped[date] = mapped_column(primary_key=True)
    week_start: Mapped[date]
    month_start: Mapped[date]
    quarter: Mapped[int]
    year: Mapped[int]
    weekday: Mapped[int]


class DimCustomer(Base):
    """One customer of one dataset, known only by a number of our own."""

    __tablename__ = "dim_customer"
    __table_args__ = (UniqueConstraint("dataset_key", "customer_ref"),)

    customer_key: Mapped[SurrogateKey]
    dataset_key: Mapped[DatasetKey]
    customer_ref: Mapped[str]
    country: Mapped[str | None]
    first_order_date: Mapped[date | None]


class DimProduct(Base):
    """One product of one dataset."""

    __tablename__ = "dim_product"
    __table_args__ = (UniqueConstraint("dataset_key", "sku"),)

    product_key: Mapped[SurrogateKey]
    dataset_key: Mapped[DatasetKey]
    sku: Mapped[str]
    description: Mapped[str]


class FactOrderLine(Base):
    """One accepted line of an order or a return. Returns have negative amounts."""

    __tablename__ = "fact_order_lines"
    __table_args__ = (Index(None, "dataset_key", "order_date"),)

    dataset_key: Mapped[str] = mapped_column(primary_key=True)
    line_number: Mapped[int] = mapped_column(primary_key=True)
    order_ref: Mapped[str]
    order_date: Mapped[date]
    customer_key: Mapped[int | None] = mapped_column(BigInteger)
    product_key: Mapped[int] = mapped_column(BigInteger)
    country: Mapped[str | None]
    quantity: Mapped[int]
    net_amount: Mapped[Amount]
    is_return: Mapped[bool]
