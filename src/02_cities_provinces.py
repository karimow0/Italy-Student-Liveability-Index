# builds 3 small tables: regions, provinces, cities
# cities = places where at least one in-person university course is taught (2025/26)

import pandas as pd
from utils import RAW, CLEAN, norm

# ---- provinces (istat pop at 1 jan 2025) ----
pp = pd.read_csv(f'{RAW}/istat/POSAS_2025_it_Province.csv', sep=';', skiprows=1, dtype={'Codice provincia': str})
pp = pp[pp['Età'] == 999][['Codice provincia', 'Provincia', 'Totale']]
pp.columns = ['province_code', 'province_name', 'population']

# ---- comuni (istat pop) ----
pc = pd.read_csv(f'{RAW}/istat/POSAS_2025_it_Comuni.csv', sep=';', skiprows=1, dtype={'Codice comune': str})
pc = pc[pc['Età'] == 999][['Codice comune', 'Comune', 'Totale']]
pc.columns = ['city_id', 'city_name', 'population']
pc['province_code'] = pc['city_id'].str[:3]
# south tyrol has double names like Bolzano/Bozen, we match on the italian one
pc['key'] = pc['city_name'].str.split('/').str[0].map(norm)

# ---- region of each province ----
# istat pop file has no region, the police file has both so we take it from there
cr = pd.read_excel(f'{RAW}/crime/crime_2024_province.xlsx', sheet_name='Province', skiprows=9, usecols='A:C')
cr.columns = ['anno', 'region_name', 'province_name']
cr = cr[cr['anno'] == 2024]

# names that are different between police file and istat
fix_prov = {
    'Aosta': "Valle d'Aosta/Vallée d'Aoste",
    'Bolzano': 'Bolzano/Bozen',
    'Forlì - Cesena': 'Forlì-Cesena',
    'Massa Carrara': 'Massa-Carrara',
    'Pesaro - Urbino': 'Pesaro e Urbino',
    'Reggio Calabria': 'Reggio di Calabria',
    'Reggio Emilia': "Reggio nell'Emilia",
}
cr['province_name'] = cr['province_name'].replace(fix_prov)
prov = pp.merge(cr[['province_name', 'region_name']], on='province_name', how='left')
# sud sardegna is not in police file (they still use the old 4 sardinian provinces)
prov.loc[prov['province_name'] == 'Sud Sardegna', 'region_name'] = 'Sardegna'
print('provinces without region:', prov['region_name'].isna().sum())

# ---- courses -> cities ----
of = pd.read_csv(f'{RAW}/ustat/offerta_formativa.csv', sep=';', encoding='cp1252', dtype=str)
of = of[of['ANNO'] == '2025']
of = of[~of['Ateneo'].str.contains('telematica', case=False)]           # online unis out
of = of[~of['DIDATTICA'].isin(['Prevalentemente a distanza', 'Teledidattica'])]  # online courses out
of = of[of['SedeCorso_Provincia'] != 'PROVINCIA ESTERA']

of['key'] = of['SedeCorso_Comune'].map(norm)
course_cities = of.groupby('key').size().rename('n_courses').reset_index()

cities = course_cities.merge(pc, on='key', how='left')
# some comuni names exist twice in italy (e.g. Samone, Calliano...) -> keep the one in the right province
dups = cities[cities.duplicated('key', keep=False)]
if len(dups):
    print('duplicated names, fixing with province:', dups['key'].unique())
    ofp = of[['key', 'SedeCorso_Provincia']].drop_duplicates('key')
    ofp['pkey'] = ofp['SedeCorso_Provincia'].map(norm)
    cities = cities.merge(ofp[['key', 'pkey']], on='key', how='left')
    pp['pkey'] = pp['province_name'].map(norm)
    cities = cities.merge(pp[['province_code', 'pkey']].rename(columns={'province_code': 'pc_check'}), on='pkey', how='left')
    cities = cities[(~cities['key'].isin(dups['key'])) | (cities['province_code'] == cities['pc_check'])]
    cities = cities.drop(columns=['pkey', 'pc_check'])

print('cities not found in istat:', cities[cities['city_id'].isna()]['key'].tolist())

cities = cities.dropna(subset=['city_id'])
cities = cities[['city_id', 'city_name', 'province_code', 'population', 'n_courses']]
cities['population'] = cities['population'].astype(int)

# regions table
regions = prov[['region_name']].drop_duplicates().sort_values('region_name').reset_index(drop=True)
regions['region_id'] = regions.index + 1
prov = prov.merge(regions, on='region_name')

prov[['province_code', 'province_name', 'region_id', 'population']].to_csv(f'{CLEAN}/provinces.csv', index=False)
regions[['region_id', 'region_name']].to_csv(f'{CLEAN}/regions.csv', index=False)
cities.to_csv(f'{CLEAN}/cities_all.csv', index=False)
print(len(regions), 'regions,', len(prov), 'provinces,', len(cities), 'cities with courses')
