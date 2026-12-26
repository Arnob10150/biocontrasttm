import sys

import pandas as pd
from sklearn.metrics import cohen_kappa_score

pairs = pd.read_csv(sys.argv[1])[["annotator_a", "annotator_b"]].dropna()
if pairs.empty:
    sys.exit("No complete annotation pairs")
print(len(pairs), cohen_kappa_score(pairs.annotator_a, pairs.annotator_b))
