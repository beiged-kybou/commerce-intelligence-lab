"""Finds the products that carry sales, change fastest and sell together."""

import numpy as np
import pandas as pd
from pydantic import BaseModel
from scipy.sparse import csr_matrix
from sqlalchemy.orm import Session

from intel_lab.models import Dataset
from intel_lab.warehouse.read import complete_months, query

PRODUCTS = """
SELECT sku, product AS name,
       COUNT(DISTINCT order_ref) FILTER (WHERE NOT is_return) AS orders,
       COALESCE(SUM(net_amount) FILTER (WHERE NOT is_return), 0)::float AS gross_sales,
       SUM(net_amount)::float AS net_sales,
       COALESCE(SUM(net_amount) FILTER (WHERE month_start = ANY(:recent)), 0)::float
           AS recent_sales,
       COALESCE(SUM(net_amount) FILTER (WHERE month_start = ANY(:earlier)), 0)::float
           AS earlier_sales
FROM reporting.order_lines
WHERE dataset_key = :dataset_key
GROUP BY sku, product
ORDER BY net_sales DESC, sku
"""

BASKETS = """
SELECT DISTINCT order_ref, sku
FROM reporting.order_lines
WHERE dataset_key = :dataset_key AND NOT is_return AND sku = ANY(:skus)
"""

ORDER_COUNT = """
SELECT COUNT(DISTINCT order_ref) AS orders
FROM reporting.order_lines
WHERE dataset_key = :dataset_key AND NOT is_return
"""

LIST_LENGTH = 10
COMPARED_MONTHS = 3
MONTHS_PER_YEAR = 12
# Pairs are sought among the products in the most orders, in at least this share of orders.
BASKET_PRODUCTS = 400
MINIMUM_SUPPORT = 0.01


class Product(BaseModel):
    """A top product and its share of all net sales."""

    sku: str
    name: str
    orders: int
    net_sales: float
    sales_share: float
    return_rate: float


class Mover(BaseModel):
    """A product whose sales changed, comparing the same months of two years."""

    sku: str
    name: str
    earlier_sales: float
    recent_sales: float
    change: float


class Pair(BaseModel):
    """Two products that are often in one order."""

    first: str
    second: str
    # Share of orders that contain both.
    support: float
    # Share of orders with the rarer product that also contain the other.
    confidence: float
    # How many times more often they meet than chance alone would bring.
    lift: float


class ProductReport(BaseModel):
    """The product findings."""

    products: int
    # Share of net sales that comes from the best-selling fifth of products.
    top_fifth_share: float
    top: list[Product]
    growing: list[Mover]
    shrinking: list[Mover]
    pairs: list[Pair]


def find_pairs(baskets: pd.DataFrame, names: dict[str, str], total_orders: int) -> list[Pair]:
    """Count products that meet in an order and keep the strongest pairs."""
    order_codes = pd.factorize(baskets["order_ref"])[0]
    # Sorted, so that a pair is always named in the same order.
    sku_codes, skus = pd.factorize(baskets["sku"], sort=True)
    contains = csr_matrix((np.ones(len(baskets)), (order_codes, sku_codes)))
    together = (contains.T @ contains).toarray()
    alone = np.diag(together)
    first, second = np.nonzero(np.triu(together, k=1) >= MINIMUM_SUPPORT * total_orders)
    pairs = [
        Pair(
            first=names[skus[a]],
            second=names[skus[b]],
            support=together[a, b] / total_orders,
            confidence=together[a, b] / min(alone[a], alone[b]),
            lift=together[a, b] * total_orders / (alone[a] * alone[b]),
        )
        for a, b in zip(first, second, strict=True)
    ]
    return sorted(pairs, key=lambda pair: -pair.lift)[:LIST_LENGTH]


def _movers(products: pd.DataFrame) -> list[Mover]:
    """List the products with a year of history, the largest change first."""
    known = products[products["earlier_sales"] > 0]
    ordered = known.assign(change=known["recent_sales"] - known["earlier_sales"])
    return [
        Mover.model_validate(row)
        for row in ordered.sort_values("change", ascending=False).to_dict("records")
    ]


def _top(products: pd.DataFrame) -> list[Product]:
    """List the best-selling products."""
    top = products.head(LIST_LENGTH).assign(
        sales_share=lambda table: table["net_sales"] / products["net_sales"].sum(),
        return_rate=lambda table: 1 - table["net_sales"] / table["gross_sales"],
    )
    return [Product.model_validate(row) for row in top.to_dict("records")]


def analyse_products(session: Session, dataset: Dataset) -> ProductReport:
    """Build the product report."""
    months = complete_months(dataset)
    recent = months[-COMPARED_MONTHS:]
    earlier = [month.replace(year=month.year - 1) for month in recent]
    products = query(session, PRODUCTS, dataset, recent=recent, earlier=earlier)
    has_history = len(months) >= MONTHS_PER_YEAR + COMPARED_MONTHS
    movers = _movers(products) if has_history else []
    common = products.nlargest(BASKET_PRODUCTS, "orders")
    baskets = query(session, BASKETS, dataset, skus=common["sku"].tolist())
    orders = query(session, ORDER_COUNT, dataset)["orders"].iloc[0]
    fifth = max(1, len(products) // 5)
    return ProductReport(
        products=len(products),
        top_fifth_share=products["net_sales"].head(fifth).sum() / products["net_sales"].sum(),
        top=_top(products),
        growing=movers[:LIST_LENGTH],
        shrinking=movers[::-1][:LIST_LENGTH],
        pairs=find_pairs(baskets, dict(zip(common["sku"], common["name"], strict=True)), orders),
    )
