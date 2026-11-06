import requests
from time import sleep
from random import random
from pathlib import Path
import json

url = 'https://travail-industrie.com/api/risques-industriels/points'

# manually get a cookie by passing the captcha and place it here
# invalid cookie leads to 403 Forbidden error
cookie = (
"cf_clearance=CuQxHBlLYtA3hVhDJhQksDTkyfJRwRG13-sS8MldKd8S3twCm1b5PRYoFd2qnAwGgMkrkLPfImIAQvob7JT7QmGmAGL91N4yxnNqwlA2HfWq_3NxuF4k1bpx7dOBk03O9JsXDR7BShm04IbOrjSw26F7Ae3rIPV8wjAhjtoJZ5CZgqwgNdl5U5qd4xcud6IIU9Xk-axmS7T_nBWsw5Xzp0lZJ2qqpSLZfCLHr_ief1S6AP_W3vV9MKDLzDtyC8FRRjJ4hJ6JtN0heCSUXgaogPQlxgrc0rcrq0qQYSb_AU-aHnEYHunHL7hQPfmA3gjcTDtdG05xH4WZT5x44DPqFsSSxlifTeylGsa9yF8Wh8QOHQ-IDfbqkom5-up0d6niN-ey9MkzQMNdvL2Vmp3jZzV9afBShjB7SpKya9qF019YJdmQ1KWqXnaMLF4umq8"
)

headers = {
    'accept': 'application/json',
    'accept-language': 'fr,fr-FR;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
    'cache-control': 'no-cache',
    'pragma': 'no-cache',
    'priority': 'u=1, i',
    'referer': 'https://travail-industrie.com/risques-industriels',
    'sec-ch-ua': '"Not:A-Brand";v="8", "Chromium";v="156", "Microsoft Edge";v="156"',
    'sec-ch-ua-arch': '"x86"',
    'sec-ch-ua-bitness': '"64"',
    'sec-ch-ua-full-version': '"156.0.4314.58"',
    'sec-ch-ua-full-version-list': '"Not:A-Brand";v="8.0.0.0", "Chromium";v="156.0.8078.80", "Microsoft Edge";v="156.0.4314.58"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-model': '""',
    'sec-ch-ua-platform': '"Windows"',
    'sec-ch-ua-platform-version': '"19.0.0"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-origin',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36 Edg/156.0.0.0',
    'cookie': cookie,
}


def scrap_icpe_industrial_facilities():

    france_lat = list(range(42,52))
    france_lon = list(range(-5,9))

    scraped_data = list()
    any_truncated = False

    for lat in france_lat:
        for lon in france_lon:
            bbox = f"{float(lon)},{float(lat)},{float(lon)+1.},{float(lat)+1}"
            params = {
                'types': 'icpe',
                'bbox': bbox
            }

            print(f"Requesting {url} with params {params}")

            response = requests.get(
                url,
                params=params,
                headers=headers,
            )
            
            response.raise_for_status()
            response_content = response.json()
            print(f"Got response of length {len(response_content["points"])} (truncated={response_content["truncated"]})")

            if response_content["truncated"]:
                any_truncated = True

            scraped_data.extend(response_content["points"][:])

            sleep(random())

    if any_truncated:
        print("Warning: at least one result was truncated because the requested area contained more result than the response size limit. Dataset is incomplete.")
    
    return scraped_data


if __name__ == "__main__":
    scraped_data = scrap_icpe_industrial_facilities()
    output_dir = Path("data/industrial_facilities")
    filename = "other_icpe_industrial_facilities.json"

    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir/filename, "w") as f:
        json.dump(
            {
                "points" : scraped_data,
                "truncated" : False,
            },
            f, 
            indent=2, 
            ensure_ascii=False
        )

