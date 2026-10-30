"""
Loads a CSV file in data/water_analyses downloaded from https://www.data.gouv.fr/datasets/resultats-du-controle-sanitaire-de-leau-distribuee-commune-par-commune. 
Creates a smaller sample and saves it to data_samples.
This is a brutal data reading test where all the data is read, and can be improved by reading only some columns or processing it in chunks.
"""

import pandas as pd
from pathlib import Path
from time import perf_counter


water_analyses_dir = Path("data/water_analyses")
for year_analyses in water_analyses_dir.glob("dis-*"):

    start = perf_counter()

    year = year_analyses.name.split("-")[1]

    print(f"Found analysis for year {year}")
    analyses_result_file = year_analyses / f"DIS_RESULT_{year}.txt"
    analyses_sample_file = year_analyses / f"DIS_PLV_{year}.txt"

    water_analyses_results_df = pd.read_csv(
        analyses_result_file,
        usecols=[
            "cddept",
            "referenceprel",
            "cdparametresiseeaux",
            "libmajparametre",
            "qualitparam",
            "insituana",
            "rqana",
            "cdunitereferencesiseeaux",
            "cdunitereference",
            "limitequal",
            "refqual",
            "valtraduite",
        ]
    )
    print(f"File {analyses_result_file} loaded in pandas.")

    samples_dir = Path("data_samples")
    output_dir = samples_dir / year_analyses.name
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"DIS_RESULT_{year}_sample.txt"
    water_analyses_results_df.head(1000).to_csv(output_file)

    print(f"Created sample file {output_file} in {perf_counter()-start}s.")

    start = perf_counter()
    water_analyses_samples_df = pd.read_csv(
        analyses_sample_file
    )
    output_file = output_dir / f"DIS_PLV_{year}_sample.txt"
    water_analyses_samples_df.head(1000).to_csv(output_file)
    print(f"Created sample file {output_file} in {perf_counter()-start}s.")


    