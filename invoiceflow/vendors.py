"""Vendor master data, loaded from data/vendors.csv."""
import csv
from functools import lru_cache
from pathlib import Path

VENDORS_CSV = Path(__file__).resolve().parent.parent / "data" / "vendors.csv"


class UnknownVendorError(KeyError):
    pass


@lru_cache(maxsize=1)
def load_vendors():
    with open(VENDORS_CSV, newline="", encoding="utf-8") as f:
        return {row["vendor_id"]: row for row in csv.DictReader(f)}


def get_vendor(vendor_id):
    try:
        return load_vendors()[vendor_id]
    except KeyError:
        raise UnknownVendorError(vendor_id) from None
