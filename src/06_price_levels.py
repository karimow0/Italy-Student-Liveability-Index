# how expensive is daily life in each region compared to italy (=100)
# istat experimental "spatial price index" 2022 - food, drinks, clothes, home stuff, restaurants
# its the only official source for price LEVELS by area (normal inflation index cant compare places)
# trentino and alto adige are separate in istat so we put it at province level

import pandas as pd
from utils import RAW, CLEAN, norm

x = pd.read_excel(f'{RAW}/istat/istat_spatial_price_index_2022.xlsx', sheet_name=0, header=None)
# region names are in col 0, the last column is the aggregate of the 5 divisions
x = x.iloc[3:25, [0, x.shape[1] - 1]].dropna()
x.columns = ['istat_region', 'price_index']
x = x[~x['istat_region'].isin(['Min', 'Max'])]
# print(x.to_string(index=False))

# match istat region names to ours (ours come from the police file)
ours = pd.read_csv(f'{CLEAN}/regions.csv')
prov = pd.read_csv(f'{CLEAN}/provinces.csv', dtype={'province_code': str}).merge(ours, on='region_id')

x['k'] = x['istat_region'].map(norm)
prov['k'] = prov['region_name'].map(norm)
prov = prov.merge(x[['k', 'price_index']], on='k', how='left')

# trentino-alto adige: trento (022) -> Trentino, bolzano (021) -> Alto Adige
pi = x.set_index('istat_region')['price_index']
prov.loc[prov['province_code'] == '022', 'price_index'] = pi['Trentino']
prov.loc[prov['province_code'] == '021', 'price_index'] = pi['Alto Adige']

print('provinces without price index:', prov[prov['price_index'].isna()]['province_name'].tolist())
prov['price_index'] = prov['price_index'].astype(float).round(1)
prov[['province_code', 'price_index']].to_csv(f'{CLEAN}/province_price_index.csv', index=False)
