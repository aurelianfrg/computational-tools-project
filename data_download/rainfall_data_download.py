"""
Downloading dataset of total rainfall measurements every month, from https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-mensuelles 
"""

import requests
from pathlib import Path
import gzip
import io

# limit download to "2025-2026" files
# other files are about period 1950-2024

def rainfall_data_download(file_filter: str = "2025"):

    base_url = "https://www.data.gouv.fr/api/2/datasets/6569b3d7d193b4daf2b43edc/resources/?type=main&page_size={}&page={}&lang=fr"
    output_dir = Path("data/rainfall")

    # request number of available files
    available_files_response = requests.get(
        base_url.format(1, 1)
    )

    files_amount = available_files_response.json()["total"]

    available_files_response = requests.get(
        base_url.format(files_amount, 1)
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    for file_info in available_files_response.json()["data"]:

        filename = file_info["title"] + ".csv"
        if file_filter not in filename:
            print(f"Skipping {filename}")
            continue
        print(f"Downloading {filename}")

        download_url = file_info["url"]
        output_file = output_dir / filename
        response = requests.get(download_url)
        with open(output_file, "wb") as f:
            zip_content = gzip.open(io.BytesIO(response.content), "r")
            f.write(zip_content.read())

if __name__ == "__main__":
    rainfall_data_download()