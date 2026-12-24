"""Adapter for the Olist marketplace: order lines, deliveries with reviews, and seller leads."""

import zipfile
from datetime import date
from pathlib import Path

import pandas as pd

from intel_lab.ingestion.contract import CANONICAL_COLUMNS, first_reason
from intel_lab.ingestion.manifest import Manifest

TIMEZONE = "America/Sao_Paulo"
# Outside these days the file holds only a few scattered orders.
FIRST_FULL_DAY = date(2017, 1, 5)
LAST_FULL_DAY = date(2018, 8, 21)
NOT_SALES = ("canceled", "unavailable")
UNKNOWN = "unknown"

STATES = {
    "AC": "Acre",
    "AL": "Alagoas",
    "AM": "Amazonas",
    "AP": "Amapá",
    "BA": "Bahia",
    "CE": "Ceará",
    "DF": "Distrito Federal",
    "ES": "Espírito Santo",
    "GO": "Goiás",
    "MA": "Maranhão",
    "MG": "Minas Gerais",
    "MS": "Mato Grosso do Sul",
    "MT": "Mato Grosso",
    "PA": "Pará",
    "PB": "Paraíba",
    "PE": "Pernambuco",
    "PI": "Piauí",
    "PR": "Paraná",
    "RJ": "Rio de Janeiro",
    "RN": "Rio Grande do Norte",
    "RO": "Rondônia",
    "RR": "Roraima",
    "RS": "Rio Grande do Sul",
    "SC": "Santa Catarina",
    "SE": "Sergipe",
    "SP": "São Paulo",
    "TO": "Tocantins",
}


def _file(path: Path, name: str) -> pd.DataFrame:
    """Read one CSV file from an archive."""
    with zipfile.ZipFile(path) as archive, archive.open(name) as file:
        return pd.read_csv(file, encoding="utf-8-sig")


def _table(path: Path, name: str) -> pd.DataFrame:
    """Read one table of the source."""
    return _file(path, f"olist_{name}_dataset.csv")


def _moments(texts: pd.Series) -> pd.Series:
    """Read local times. In the hour that a clock change repeats, take the later reading."""
    times = pd.to_datetime(texts)
    return times.dt.tz_localize(TIMEZONE, ambiguous=False, nonexistent="shift_forward")  # type: ignore[arg-type]


def _orders(path: Path) -> pd.DataFrame:
    """Read the orders with their buyer and state."""
    orders = _table(path, "orders").merge(_table(path, "customers"), on="customer_id")
    orders["ordered_at"] = _moments(orders["order_purchase_timestamp"])
    orders["region"] = orders["customer_state"].map(STATES)
    return orders


def _in_full_period(ordered_at: pd.Series) -> pd.Series:
    """Tell which orders fall in the days that the file covers fully."""
    return ordered_at.dt.date.between(FIRST_FULL_DAY, LAST_FULL_DAY)


def _categories(path: Path) -> pd.DataFrame:
    """Return the English category of each product. The source publishes no product names."""
    english = _file(path, "product_category_name_translation.csv")
    products = _table(path, "products").merge(english, on="product_category_name", how="left")
    category = products["product_category_name_english"].fillna(products["product_category_name"])
    return products[["product_id"]].assign(sku=category.fillna(UNKNOWN))


def read(path: Path) -> pd.DataFrame:
    """Read one line per item sold. A category stands in for the missing product name."""
    lines = _table(path, "order_items").merge(_orders(path), on="order_id")
    lines = lines.merge(_categories(path), on="product_id")
    lines = lines.sort_values(["order_id", "order_item_id"], ignore_index=True)
    lines = lines.rename(
        columns={
            "order_id": "order_ref",
            "customer_unique_id": "customer_ref",
            "price": "unit_price",
        }
    )
    lines["description"] = lines["sku"].str.replace("_", " ")
    lines = lines.assign(quantity=1, discount=0.0, is_return=False)
    lines["excluded_because"] = first_reason(
        lines,
        [
            ("order_not_a_sale", lines["order_status"].isin(NOT_SALES)),
            ("outside_full_period", ~_in_full_period(lines["ordered_at"])),
        ],
    )
    return lines[list(CANONICAL_COLUMNS)]


def read_deliveries(manifest: Manifest) -> pd.DataFrame:
    """Read one row per delivered order, with its dates and its latest review."""
    path = manifest.file_path
    orders = _orders(path)
    orders = orders[_in_full_period(orders["ordered_at"]) & (orders["order_status"] == "delivered")]
    reviews = _table(path, "order_reviews").sort_values(["review_answer_timestamp", "review_id"])
    orders = orders.merge(
        reviews.drop_duplicates("order_id", keep="last")[["order_id", "review_score"]],
        on="order_id",
        how="left",
    )
    items = _table(path, "order_items").groupby("order_id")
    amounts = items.agg(goods_amount=("price", "sum"), freight_amount=("freight_value", "sum"))
    orders = orders.merge(amounts, left_on="order_id", right_index=True)
    return pd.DataFrame(
        {
            "order_ref": orders["order_id"],
            "region": orders["region"],
            "ordered_at": orders["ordered_at"],
            "shipped_at": _moments(orders["order_delivered_carrier_date"]),
            "delivered_at": _moments(orders["order_delivered_customer_date"]),
            "promised_on": pd.to_datetime(orders["order_estimated_delivery_date"]).dt.date,
            "goods_amount": orders["goods_amount"],
            "freight_amount": orders["freight_amount"],
            "review_score": orders["review_score"].astype("Int64"),
        }
    )


def read_leads(manifest: Manifest) -> pd.DataFrame:
    """Read one row per business that was asked to sell on the marketplace."""
    funnel = manifest.extra_files[0].file_path
    leads = _table(funnel, "marketing_qualified_leads").merge(
        _table(funnel, "closed_deals"), on="mql_id", how="left"
    )
    items = _table(manifest.file_path, "order_items").merge(_orders(manifest.file_path))
    sold = items[~items["order_status"].isin(NOT_SALES)].groupby("seller_id")
    sales = sold.agg(first_sale_at=("ordered_at", "min"), sales_amount=("price", "sum"))
    leads = leads.merge(sales, left_on="seller_id", right_index=True, how="left")
    return pd.DataFrame(
        {
            "lead_ref": leads["mql_id"],
            "source": leads["origin"].fillna(UNKNOWN),
            "contacted_on": pd.to_datetime(leads["first_contact_date"]).dt.date,
            "won_at": _moments(leads["won_date"]),
            "first_sale_at": leads["first_sale_at"],
            "sales_amount": leads["sales_amount"].fillna(0.0),
        }
    )
