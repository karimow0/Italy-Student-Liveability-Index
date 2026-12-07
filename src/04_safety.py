# crime rate per 100k people, by province (2024)
# crimes = police data (Ministero dell'Interno), pop = istat 1 jan 2025
#
# we keep 2 numbers:
#  - total crimes (everything, also online fraud etc)
#  - "street" crimes = the ones a student actually worries about: assault, sexual violence,
#    pickpocketing, bag snatching, home burglary, robbery, murder/attempted murder

import warnings
import pandas as pd
from utils import RAW, CLEAN

warnings.filterwarnings('ignore')   # openpyxl complains about print area, not important

cr = pd.read_excel(f'{RAW}/crime/crime_2024_province.xlsx', sheet_name='Province', skiprows=10, header=None)
cr = cr[cr[0] == 2024]

# column positions in the excel (checked by hand, the header is 3 rows merged)
street_cols = {
    6: 'murder', 11: 'attempted_murder', 19: 'assault', 20: 'beating', 23: 'sexual_violence',
    31: 'bag_snatching', 32: 'pickpocketing', 34: 'home_burglary', 43: 'robbery',
}
df = cr[[2, 3] + list(street_cols)].copy()
df.columns = ['province_name', 'total_crimes'] + list(street_cols.values())
df['street_crimes'] = df[list(street_cols.values())].sum(axis=1)

fix_prov = {
    'Aosta': "Valle d'Aosta/Vallée d'Aoste", 'Bolzano': 'Bolzano/Bozen', 'Forlì - Cesena': 'Forlì-Cesena',
    'Massa Carrara': 'Massa-Carrara', 'Pesaro - Urbino': 'Pesaro e Urbino',
    'Reggio Calabria': 'Reggio di Calabria', 'Reggio Emilia': "Reggio nell'Emilia",
}
df['province_name'] = df['province_name'].replace(fix_prov)

prov = pd.read_csv(f'{CLEAN}/provinces.csv', dtype={'province_code': str})

# police still uses the old sardinian provinces: their "Cagliari" also covers Sud Sardegna
# (checked: the 4 sardinian provinces sum to the region total). so we add the pop together
pop = prov.set_index('province_name')['population'].copy()
pop_for_crime = pop.copy()
pop_for_crime['Cagliari'] = pop['Cagliari'] + pop['Sud Sardegna']

df['pop'] = df['province_name'].map(pop_for_crime)
print('provinces not matched:', df[df['pop'].isna()]['province_name'].tolist())

df['crime_rate'] = df['total_crimes'] / df['pop'] * 100000
df['street_crime_rate'] = df['street_crimes'] / df['pop'] * 100000

out = prov[['province_code', 'province_name']].merge(df, on='province_name', how='left')
# sud sardegna gets the same rate as cagliari (same police area)
cag = out['province_name'] == 'Cagliari'
sud = out['province_name'] == 'Sud Sardegna'
for c in ['crime_rate', 'street_crime_rate']:
    out.loc[sud, c] = out.loc[cag, c].values[0]

out = out[['province_code', 'total_crimes', 'street_crimes', 'crime_rate', 'street_crime_rate']].round(1)
# sud sardegna has no counts (NaN) so pandas made the column float -> back to int
out[['total_crimes', 'street_crimes']] = out[['total_crimes', 'street_crimes']].astype('Int64')
out.to_csv(f'{CLEAN}/province_crime.csv', index=False)

print(out.describe().round(0))
print(out.merge(prov, on='province_code').sort_values('street_crime_rate', ascending=False)
      [['province_name', 'crime_rate', 'street_crime_rate']].head(8).to_string(index=False))
