import pandas as pd
from pathlib import Path
from time import perf_counter


water_analyses_dir = Path("data/water_analyses")
for year_analyses in water_analyses_dir.glob("dis-*"):

    start = perf_counter()

    year = year_analyses.name.split("-")[1]

    print(f"Found analysis for year {year}")
    analyses_result_file = list(year_analyses.glob(f"DIS_RESULT_{year}.txt"))[0]

    water_analyses_results_df = pd.read_csv(analyses_result_file, usecols=["libmajparametre", "cdparametresiseeaux"])
    print(f"File {analyses_result_file} loaded in pandas.")

    # measures_types = water_analyses_results_df["libmajparametre"]
    # unique_measure_types = measures_types.unique()

    water_analyses_results_df.groupby(["libmajparametre", "cdparametresiseeaux"]).nunique().to_csv("data_samples/measure_types.csv")
    water_analyses_results_df.groupby(["libmajparametre", "cdparametresiseeaux"]).value_counts().to_csv("data_samples/measure_types_counts.csv")

