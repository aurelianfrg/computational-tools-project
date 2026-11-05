"""
Downloads undeground water data from a zip download link requested to ADES agency.
This type of download link can only be requested for a single region, so this data is limited to region "Auvergne Rhône-Alpes".
"""

import requests
from pathlib import Path
from zipfile import ZipFile
import io


def underground_water_data_download():

    url = "https://ades.eaufrance.fr/fexport/07db625b-bd6e-450e-bb3d-7bdbc32c903a_202611116013.zip"
    output_dir = Path("data/underground_water")

    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"requesting {url}")
    response = requests.get(url)

    print(f"extracting data to {output_dir}")
    zip_content = ZipFile(io.BytesIO(response.content), "r")
    zip_content.extractall(output_dir)



if __name__ == "__main__":
    underground_water_data_download()