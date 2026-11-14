import requests
from pathlib import Path
from zipfile import ZipFile
import io


def land_cover_data_download():

    url = "https://www.statistiques.developpement-durable.gouv.fr/media/2548/download?inline"
    output_dir = Path("data/land_cover")

    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"requesting {url}")
    response = requests.get(url)

    print(f"extracting data to {output_dir}")
    zip_content = ZipFile(io.BytesIO(response.content), "r")
    filename = zip_content.filelist[0]
    file_content = zip_content.read(filename)
    (output_dir / "corine_land_cover_44cats.csv").write_bytes(file_content)



if __name__ == "__main__":
    land_cover_data_download()