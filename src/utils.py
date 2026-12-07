# small helper functions used in more scripts
import os
import re
import unicodedata

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RAW = os.path.join(ROOT, 'data', 'raw')
CLEAN = os.path.join(ROOT, 'data', 'clean')


def norm(s):
    # makes names comparable: "Forlì" / "FORLI'" / "forli" -> "forli"
    if s is None or (isinstance(s, float)):
        return s
    s = str(s).strip().lower()
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    s = s.replace("'", ' ').replace('-', ' ').replace('/', ' ')
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def to_num(series):
    # italian numbers "1.234,56" -> 1234.56
    # anything that is not a number ('N' = not available in ustat files) becomes NaN
    s = (series.astype(str).str.replace('.', '', regex=False)
         .str.replace(',', '.', regex=False).str.strip())
    return pd.to_numeric(s, errors='coerce')
