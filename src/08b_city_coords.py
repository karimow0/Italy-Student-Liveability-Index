# lat/lon for the cities (for the map in the dashboard)
# source: openstreetmap nominatim (data (c) openstreetmap contributors, ODbL)
# their rules: max 1 request per second + a user agent. we save the result so we only ask once

import os
import time
import pandas as pd
import requests
from utils import RAW, CLEAN

out_file = f'{RAW}/manual/city_coords.csv'
done = pd.read_csv(out_file, dtype={'city_id': str}) if os.path.exists(out_file) else pd.DataFrame(columns=['city_id', 'lat', 'lon'])

cities = pd.read_csv(f'{CLEAN}/cities_all.csv', dtype={'city_id': str, 'province_code': str})
prov = pd.read_csv(f'{CLEAN}/provinces.csv', dtype={'province_code': str})
cities = cities.merge(prov[['province_code', 'province_name']], on='province_code')
cities = cities[(cities['n_courses'] >= 10) & (~cities['city_id'].isin(done['city_id']))]

rows = []
for _, c in cities.iterrows():
    name = c['city_name'].split('/')[0]
    r = requests.get('https://nominatim.openstreetmap.org/search',
                     params={'city': name, 'county': c['province_name'].split('/')[0], 'country': 'Italy',
                             'format': 'json', 'limit': 1},
                     headers={'User-Agent': 'italy-student-livability-index (portfolio project)'}, timeout=30)
    res = r.json()
    if not res:   # try without province
        time.sleep(1.1)
        res = requests.get('https://nominatim.openstreetmap.org/search',
                           params={'city': name, 'country': 'Italy', 'format': 'json', 'limit': 1},
                           headers={'User-Agent': 'italy-student-livability-index (portfolio project)'}, timeout=30).json()
    if res:
        rows.append({'city_id': c['city_id'], 'lat': float(res[0]['lat']), 'lon': float(res[0]['lon'])})
        # save every time, so if it stops we dont lose what we have
        pd.concat([done, pd.DataFrame(rows)]).to_csv(out_file, index=False)
    else:
        print('not found:', name)
    time.sleep(1.1)

print(len(done) + len(rows), 'cities with coordinates')
