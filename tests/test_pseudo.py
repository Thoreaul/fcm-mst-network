"""The pseudo data have the layout every loader expects."""

import calendar

import numpy as np
import pandas as pd

from fcm_network.data import pseudo
from fcm_network.data.inputs import load_inputs
from fcm_network.mechanism.failures import FAILED


def test_failed_fcms_match_the_coded_events():
    assert pseudo.FAILED_IDS == {k: v[1][:7] for k, v in FAILED.items()}


def test_panel_layout_and_failure_exits():
    mac = pseudo.macro(1)
    main, lookup, ev, gsib, _ = pseudo.fcm_panel(mac, 2)
    assert list(main.columns) == pseudo.MAIN_COLUMNS
    assert set(main["Bank/Nonbank"]) <= {"Bank", "NonBank"} and set(main["FCM BD"]) <= {"FCM", "FCM BD"}
    assert set(lookup.columns) >= {"ID", "Name", "First month"}
    month = main["Month"].map(list(calendar.month_name).index)
    per = pd.PeriodIndex(pd.to_datetime(dict(year=main["Year"], month=month, day=1)), freq="M")
    for fid, mo in pseudo.FAILED_IDS.items():
        last = per[main["ID_For"].to_numpy() == fid].max()
        assert last < pd.Period(mo)
    assert set(ev["kind"]) <= {"succession", "merger", "exit"}
    assert set(gsib.columns) == {"ID_For", "gsib_parent", "ambiguous"}
    bank_ids = set(main.loc[main["Bank/Nonbank"] == "Bank", "ID_For"].astype(int))
    assert bank_ids <= set(gsib["ID_For"])  # every bank FCM, successor IDs included, has a parent flag
    assert {"succession", "merger", "exit"} <= set(ev["kind"])


def test_load_inputs_reads_the_pseudo_workbook(tmp_path):
    mac = pseudo.macro(1)
    main, lookup, *_ = pseudo.fcm_panel(mac, 2)
    path = tmp_path / "w.xlsx"
    with pd.ExcelWriter(path) as w:
        main[main["Year"] <= 2009].to_excel(w, sheet_name="MainData", index=False)
        lookup.to_excel(w, sheet_name="IDlookup", index=False)
    pseudo.public_inputs(mac, tmp_path / "inputs", 3)
    cfg, panel, attrs, sw, shocks, df = load_inputs(str(path), str(tmp_path / "inputs" / "macro_monthly.csv"))
    assert panel["ID_For"].nunique() > 50
    assert {"bank", "bd", "foreign"} <= set(attrs.columns) and attrs["bank"].any() and not attrs["bank"].all()
    assert np.isfinite(shocks["dVIX"].dropna()).all() and len(df) > 0
