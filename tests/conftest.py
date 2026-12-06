import networkx as nx
import numpy as np
import pandas as pd
import pytest


def random_tree(n: int, seed: int) -> nx.Graph:
    """Uniform random labelled tree (via a random Pruefer sequence)."""
    rng = np.random.default_rng(seed)
    return nx.from_prufer_sequence(rng.integers(0, n, n - 2).tolist())


@pytest.fixture
def toy_raw():
    """Three FCMs over six months with a gap, a zero base and a duplicate."""
    rows = [
        # id, year, month, O, S
        (1, 2002, 3, 100.0, 10.0),
        (1, 2002, 4, 110.0, 10.0),
        (1, 2002, 5, 121.0, 0.0),
        (1, 2002, 6, 133.1, 5.0),
        (2, 2002, 3, 100.0, 0.0),
        (2, 2002, 4, 0.0, 0.0),  # zero domestic balance: dropped
        (2, 2002, 5, 50.0, 0.0),  # follows a dropped month: no growth rate
        (2, 2002, 6, 55.0, 0.0),
        (3, 2002, 5, 200.0, 20.0),  # enters in May
        (3, 2002, 6, 220.0, 20.0),
        (3, 2002, 6, 220.0, 20.0),  # exact duplicate
    ]
    df = pd.DataFrame(rows, columns=["ID_For", "y", "m", "O", "S"])
    return pd.DataFrame(
        {
            "ID_For": df["ID_For"].astype("Int64"),
            "Date": pd.to_datetime({"year": df["y"], "month": df["m"], "day": 1}),
            "O": df["O"],
            "S": df["S"],
        }
    )
