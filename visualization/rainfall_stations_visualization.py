"""Visualizing measure instruments locations"""

import folium
from pathlib import Path
import pandas as pd

columns = ["NUM_POSTE","NOM_USUEL","LAT","LON","ALTI"]

data_dir = Path("data/rainfall")
files = list(data_dir.glob("*.csv"))

if len(files) > 0:
    rainfall_df = pd.read_csv(files.pop(0), sep=";", usecols=columns)
    for file in files:
        rainfall_df = pd.concat((rainfall_df, pd.read_csv(file, sep=";", usecols=columns)))


    stations = rainfall_df.drop_duplicates()
    print(stations)

    # map creation
    map = folium.Map(tiles=None)
    folium.TileLayer(
        tiles="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        attr="&copy; <a href='https://www.openstreetmap.org/copyright'>OpenStreetMap</a> contributors",
        referrer_policy="no-referrer-when-downgrade",
    ).add_to(map)

    for index, station in stations.iterrows():
        map.add_child(
            folium.Circle(
                location=(station["LAT"], station["LON"]),
                popup=folium.Popup(station["NOM_USUEL"])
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
