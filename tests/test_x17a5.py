import pytest

from fcm_network.appendix import x17a5 as xr

SOFC = """
STATEMENT OF FINANCIAL CONDITION
December 31, 2019 (In thousands)
Assets
Cash and cash equivalents $ 12,345
Total assets $ 1,234,567
Liabilities and member's equity
Payables to customers 900,000
Total liabilities 1,000,000
Liabilities subordinated to claims of general creditors (Note 7) 150,000
Member's equity
Total stockholder's equity 84,567
"""


def test_extract_reads_three_lines():
    r = xr.extract("Report cover page ... statement of financial condition (see page 3)\n" + SOFC)
    assert r["total_assets"] == pytest.approx(1234567)
    assert r["subordinated"] == pytest.approx(150000)
    assert r["total_equity"] == pytest.approx(84567)
    assert r["has_subordinated_line"]


def test_missing_subordinated_line():
    r = xr.extract(SOFC.replace("Liabilities subordinated to claims of general creditors (Note 7) 150,000\n", ""))
    assert r["subordinated"] is None and not r["has_subordinated_line"]
