# rent per m2 per month from agenzia entrate OMI (official, CC-BY 4.0, "Agenzia delle Entrate - OMI")
# every city is split in zones (B = center, C = semi-center, D = suburbs, E/R = outside)
# we keep normal residential flats ("Abitazioni civili", state NORMALE)
# files downloaded by hand from the agenzia entrate reserved area -> data/raw/omi/

import glob
import pandas as pd
from utils import RAW, CLEAN, to_num

zone_types = {'B': 'Centrale', 'C': 'Semicentrale', 'D': 'Periferica', 'E': 'Suburbana', 'R': 'Rurale'}

frames = []
for f in sorted(glob.glob(f'{RAW}/omi/*/QI_*_VALORI.csv')):
    # first line is a title, header is on line 2. file ends every row with ";" -> extra empty col
    v = pd.read_csv(f, sep=';', skiprows=1, dtype=str, encoding='latin-1')
    sem = f.split('_')[-2]                  # e.g. 20261 -> 2026_S1
    v['semester'] = sem[:4] + '_S' + sem[4]
    frames.append(v)
v = pd.concat(frames)
print('rows:', len(v), v['semester'].value_counts().to_dict())

v = v[(v['Descr_Tipologia'] == 'Abitazioni civili') & (v['Stato'] == 'NORMALE')]

# careful: Comune_ISTAT uses OLD codes (monza is still in milan province: 015149, now its 108033)
# so we match on the cadastral code (Comune_amm, e.g. F704 = Monza) which never changes
el = pd.read_csv(f'{RAW}/istat/elenco_comuni.csv', sep=';', encoding='latin-1', dtype=str)
cat_col = [c for c in el.columns if 'Catastale' in c][0]
el = el.rename(columns={'Codice Comune formato alfanumerico': 'city_id', cat_col: 'Comune_amm'})
v = v.merge(el[['city_id', 'Comune_amm']], on='Comune_amm', how='left')
print('omi rows without istat code:', v['city_id'].isna().sum())
v['zone_type'] = v['Fascia'].map(zone_types)
v['rent_min_m2'] = to_num(v['Loc_min'])
v['rent_max_m2'] = to_num(v['Loc_max'])
v = v.rename(columns={'Zona': 'zone_code'})

# sometimes there is no rent value (only sale prices) -> drop
v = v.dropna(subset=['rent_min_m2', 'rent_max_m2'])
v = v[v['rent_min_m2'] > 0]

out = (v.groupby(['city_id', 'semester', 'zone_code', 'zone_type'], as_index=False)
        [['rent_min_m2', 'rent_max_m2']].mean().round(2))

# only cities we have in our db (the ones with courses)
cities = pd.read_csv(f'{CLEAN}/cities_all.csv', dtype={'city_id': str})
miss = cities[~cities['city_id'].isin(out['city_id'])]
print('cities with courses but no omi rent:', len(miss), miss.sort_values('n_courses', ascending=False)[['city_name', 'n_courses']].head(10).values.tolist())
out = out[out['city_id'].isin(cities['city_id'])]

print('dup keys:', out.duplicated(['city_id', 'semester', 'zone_code']).sum())
out.to_csv(f'{CLEAN}/rent_quotes.csv', index=False)
print(len(out), 'rent rows saved')

# quick look: room price (30 m2) in center+semicenter, latest semester
last = out[(out['semester'] == out['semester'].max()) & out['zone_type'].isin(['Centrale', 'Semicentrale'])]
last = last.assign(mid=(last['rent_min_m2'] + last['rent_max_m2']) / 2).groupby('city_id')['mid'].mean() * 30
last = cities.set_index('city_id')['city_name'].to_frame().join(last.rename('room'), how='inner')
print(last.sort_values('room', ascending=False).round(0).head(8).to_string())
print(last.sort_values('room').round(0).head(5).to_string())
