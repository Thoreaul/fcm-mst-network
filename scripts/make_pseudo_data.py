"""Write pseudo data in the layout of every input, so the whole package runs without the workbook.

python scripts/make_pseudo_data.py --out pseudo
python scripts/run_all.py --data pseudo/FCM_pseudo.xlsx --inputs pseudo/inputs --results pseudo/results \
    --data-ext pseudo/FCM_pseudo_ext.xlsx --events pseudo/transfer_events.csv \
    --appendix --gsib-map pseudo/gsib_parent_map.csv

The numbers are drawn from the model in fcm_network.data.pseudo and carry no information
about real FCMs; they only check that the code runs end to end.
"""

from __future__ import annotations

import argparse

from fcm_network.data.pseudo import write


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="pseudo")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    for k, v in write(a.out, a.seed).items():
        print(f"{k:9s} {v}")


if __name__ == "__main__":
    main()
