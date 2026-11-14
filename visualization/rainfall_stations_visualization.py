"""Visualizing weather station locations on a map. Restraining to stations with full records for the required years"""

import folium
from pathlib import Path
import pandas as pd

columns = ["NUM_POSTE","NOM_USUEL","LAT","LON","ALTI","AAAAMM","RR","TX","TN"]

data_dir = Path("data/rainfall")
files = list(data_dir.glob("*.csv"))
years = [str(y) for y in range(2018,2025)]


if len(files) > 0:
    rainfall_df = pd.read_csv(files.pop(0), sep=";", usecols=columns, dtype={"NUM_POSTE":str, "AAAAMM":str})
    for file in files:
        rainfall_df = pd.concat((rainfall_df, pd.read_csv(file, sep=";", usecols=columns, dtype={"NUM_POSTE":str, "AAAAMM":str})))

    valid_time_period = (rainfall_df["AAAAMM"].str[0:4].isin(years))
    rainfall_df = rainfall_df[valid_time_period]
    partial_rows = rainfall_df["RR"].isna() | rainfall_df["TX"].isna() | rainfall_df["TN"].isna() 
    partial_stations = set(rainfall_df[partial_rows]["NUM_POSTE"].drop_duplicates().to_list())

    stations=pd.DataFrame(rainfall_df, columns=["NUM_POSTE","NOM_USUEL","LAT","LON"]).drop_duplicates()
    # stations=stations[~(stations["NUM_POSTE"].isin(partial_stations))]

    stations = stations.drop_duplicates()

    print(f"{len(stations)-len(partial_stations)} with full records.")
    print(f"{len(partial_stations)} not 100% available during years {years}.")

    # map creation
    map = folium.Map(tiles=None)
    folium.TileLayer(
        tiles="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        attr="&copy; <a href='https://www.openstreetmap.org/copyright'>OpenStreetMap</a> contributors",
        referrer_policy="no-referrer-when-downgrade",
    ).add_to(map)

    for index, station in stations.iterrows():
        if station["NUM_POSTE"] not in partial_stations:
            map.add_child(
                folium.Circle(
                    location=(station["LAT"], station["LON"]),
                    popup=folium.Popup(station["NOM_USUEL"]),
                    color="#6666ff"
                )
            )
        else:
            map.add_child(
                folium.Circle(
                    location=(station["LAT"], station["LON"]),
                    popup=folium.Popup(station["NOM_USUEL"]),
                    color="#ff0000"
                )
            )
    map.save("visualization/maps/rainfall_stations.html")

# opening map in browser
from http.server import HTTPServer, SimpleHTTPRequestHandler
import webbrowser

ip = "127.0.0.1"
port = 8000
url = f"http://{ip}:{port}/visualization/maps/rainfall_stations.html"
server = HTTPServer((ip, port), SimpleHTTPRequestHandler)
webbrowser.open_new(url)
server.serve_forever()
