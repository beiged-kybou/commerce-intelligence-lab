"""The Olist adapter against a handful of invented orders."""

import zipfile
from pathlib import Path

import pandas as pd
import pytest

from intel_lab.ingestion import olist
from intel_lab.ingestion.manifest import Manifest, SourceFile

ORDERS = """order_id,customer_id,order_status,order_purchase_timestamp,order_approved_at,\
order_delivered_carrier_date,order_delivered_customer_date,order_estimated_delivery_date
A,c1,delivered,2017-10-02 10:00:00,,2017-10-03 10:00:00,2017-10-12 23:30:00,2017-10-12 00:00:00
B,c2,canceled,2017-10-02 10:00:00,,,,2017-10-20 00:00:00
C,c3,delivered,2018-10-17 10:00:00,,2018-10-18 10:00:00,2018-10-19 10:00:00,2018-10-30 00:00:00
"""
TABLES = {
    "orders": ORDERS,
    "customers": "customer_id,customer_unique_id,customer_state\nc1,p1,SP\nc2,p2,RJ\nc3,p1,SP\n",
    "order_items": "order_id,order_item_id,product_id,seller_id,price,freight_value\n"
    "A,1,x,s1,100.0,10.0\nA,2,y,s1,50.0,5.0\nB,1,x,s2,20.0,2.0\nC,1,x,s1,30.0,3.0\n",
    "products": "product_id,product_category_name\nx,beleza_saude\ny,\n",
    "order_reviews": "review_id,order_id,review_score,review_answer_timestamp\n"
    "r1,A,1,2017-10-13\nr2,A,4,2017-10-20\n",
}
FUNNEL = {
    "marketing_qualified_leads": "mql_id,first_contact_date,origin\n"
    "m1,2017-09-01,social\nm2,2017-09-01,\n",
    "closed_deals": "mql_id,seller_id,won_date\nm1,s1,2017-09-11 10:00:00\n",
}


def write_archive(path: Path, tables: dict[str, str], **others: str) -> None:
    """Save tables the way the source packs them."""
    with zipfile.ZipFile(path, "w") as archive:
        for name, text in tables.items():
            archive.writestr(f"olist_{name}_dataset.csv", text)
        for name, text in others.items():
            archive.writestr(f"{name}.csv", text)


@pytest.fixture
def manifest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Manifest:
    """Describe archives with three orders and two leads."""
    monkeypatch.setattr(SourceFile, "file_path", property(lambda file: tmp_path / file.file_name))
    english = "product_category_name,product_category_name_english\nbeleza_saude,health_beauty\n"
    write_archive(tmp_path / "orders.zip", TABLES, product_category_name_translation=english)
    write_archive(tmp_path / "funnel.zip", FUNNEL)
    return Manifest(
        key="olist",
        title="",
        source_uri="",
        license="",
        citation="",
        file_name="orders.zip",
        extra_files=[SourceFile(file_name="funnel.zip")],
        adapter="olist",
        currency="BRL",
        timezone=olist.TIMEZONE,
    )


def test_items_become_lines_with_a_reason_when_left_out(manifest: Manifest) -> None:
    lines = olist.read(manifest.file_path)
    assert lines["sku"].tolist() == ["health_beauty", "unknown", "health_beauty", "health_beauty"]
    assert lines["region"].tolist()[:3] == ["São Paulo", "São Paulo", "Rio de Janeiro"]
    reasons = lines["excluded_because"].tolist()
    assert reasons[2:] == ["order_not_a_sale", "outside_full_period"]
    assert pd.isna(reasons[0])


def test_delivery_has_order_totals_and_the_latest_review(manifest: Manifest) -> None:
    (delivery,) = olist.read_deliveries(manifest).to_dict("records")
    assert (delivery["goods_amount"], delivery["freight_amount"]) == (150.0, 15.0)
    assert delivery["review_score"] == 4
    # 23:30 on the promised day is still on time in São Paulo, though it is the next day in UTC.
    assert delivery["delivered_at"].date() == delivery["promised_on"]


def test_leads_are_linked_to_what_they_sold(manifest: Manifest) -> None:
    won, lost = olist.read_leads(manifest).to_dict("records")
    assert (won["source"], won["sales_amount"]) == ("social", 180.0)
    assert won["first_sale_at"].date().isoformat() == "2017-10-02"
    assert (lost["source"], lost["sales_amount"]) == ("unknown", 0.0)
    assert pd.isna(lost["won_at"])
