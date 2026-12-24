"""Every database table. Importing this package registers them all for migrations."""

from intel_lab.models.dataset import Dataset
from intel_lab.models.operations import FactDelivery, FactLead
from intel_lab.models.run import Run, RunStatus
from intel_lab.models.warehouse import (
    DimCustomer,
    DimDate,
    DimProduct,
    FactOrderLine,
    StagingOrderLine,
)

__all__ = [
    "Dataset",
    "DimCustomer",
    "DimDate",
    "DimProduct",
    "FactDelivery",
    "FactLead",
    "FactOrderLine",
    "Run",
    "RunStatus",
    "StagingOrderLine",
]
