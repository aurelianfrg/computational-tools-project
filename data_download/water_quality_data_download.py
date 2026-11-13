"""
Download for the main dataset of the project : water quality measures from https://www.data.gouv.fr/datasets/resultats-du-controle-sanitaire-de-leau-distribuee-commune-par-commune
"""

import requests
from pathlib import Path
from zipfile import ZipFile
import io
from tqdm import tqdm

# limit download to "2025" files
def water_quality_data_download(file_filter: str = "2025"):

    base_url = "https://www.data.gouv.fr/api/2/datasets/5cf8d9ed8b4c4110294c841d/resources/"
    output_dir = Path("data/water_quality")

    # request number of available files
    available_files_response = requests.get(
        base_url
    )
    files_amount = available_files_response.json()["total"]
    print(f"{files_amount} found files")

    available_files_response = requests.get(
        base_url.format(files_amount, 1)
    )

    output_dir.mkdir(parents=True, exist_ok=True)

    # for file_info in available_files_response.json()["data"]:

    #     filename = file_info["title"] + ".csv"
    #     if file_filter not in filename or "dept" in filename:
    #         print(f"Skipping {filename}")
    #         continue
    #     print(f"Downloading {filename}")

    #     download_url = file_info["url"]
    #     response = requests.get(download_url)
    #     zip_content = ZipFile(io.BytesIO(response.content), "r")
    #     zip_content.extractall(output_dir)

    for file_info in available_files_response.json()["data"]:

        filename = file_info["title"]
        if file_filter not in filename or "dept" in filename:
            print(f"Skipping {filename}")
            continue

        print(f"Downloading {filename}")

        download_url = file_info["url"]

        # Stream download with progress bar
        response = requests.get(download_url, stream=True)
        response.raise_for_status()

        total_size = int(response.headers.get("content-length", 0))

        buffer = io.BytesIO()

        with tqdm(
            total=total_size,
            unit="B",
            unit_scale=True,
            unit_divisor=1024,
            desc=filename,
        ) as pbar:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    buffer.write(chunk)
                    pbar.update(len(chunk))

        buffer.seek(0)

        with ZipFile(buffer, "r") as zip_content:
            zip_content.extractall(output_dir)



if __name__ == "__main__":
    water_quality_data_download("2018")