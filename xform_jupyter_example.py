from xform_jupyter import XFormJupyter
import pyspark.sql
import polars as pl
import pandas as pd

target: list[str] = None
df: pl.DataFrame | pd.DataFrame | pyspark.sql.DataFrame = None
feat_cols: list[str] = None

app = XFormJupyter(df, target_cols=target, feature_cols=feat_cols)