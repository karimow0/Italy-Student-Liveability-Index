# DSU scholarships (borse di studio) - what students REALLY got in 2024/25, per university
# source: ustat dsu open data. we only keep universities (not art academies etc)
#
# codes we use (see dsu_tracciato_2025.xlsx):
#  1 = applications, 2 = eligible (idonei), 3 = grants given
#  13 = housing applications, 14 = housing places given
#  spesa 1 = money spent on grants (calendar year 2024)

import pandas as pd
from utils import RAW, CLEAN, to_num, norm

U = f'{RAW}/ustat'

d = pd.read_csv(f'{U}/dsu_interventi_2025.csv', sep=';', encoding='cp1252', dtype=str)
d = d[d['TIPO_ISTITUTO'] == 'Ateneo']
# some rows have 7 digit codes = uni code + campus (e.g. 0150404 = Cattolica, Milan campus,
# 0270101 = Ca Foscari). first 5 digits are the normal uni code
d['CODICE_ISTITUTO'] = d['CODICE_ISTITUTO'].str[:5]
d['CODICE_INTERVENTO'] = d['CODICE_INTERVENTO'].astype(int)
d['n'] = to_num(d['INTERVENTI_LAUREA'])
d['n_extra_eu'] = to_num(d['INTERVENTI_LAUREA_EXTRA_UE'])
# there are few negative numbers (-4, -7) which make no sense -> treat as missing
d.loc[d['n'] < 0, 'n'] = None
d.loc[d['n_extra_eu'] < 0, 'n_extra_eu'] = None

codes = {1: 'applications', 2: 'eligible', 3: 'grants', 13: 'housing_applications', 14: 'housing_places'}
d = d[d['CODICE_INTERVENTO'].isin(codes)]
d['what'] = d['CODICE_INTERVENTO'].map(codes)

wide = d.pivot_table(index=['CODICE_ISTITUTO', 'NOME_REGIONE'], columns='what', values='n', aggfunc='sum').reset_index()
wide_eu = (d[d['CODICE_INTERVENTO'].isin([1, 2, 3])]
           .pivot_table(index='CODICE_ISTITUTO', columns='what', values='n_extra_eu', aggfunc='sum')
           .add_suffix('_extra_eu').reset_index())
wide = wide.merge(wide_eu, on='CODICE_ISTITUTO', how='left')

s = pd.read_csv(f'{U}/dsu_spesa_2025.csv', sep=';', encoding='cp1252', dtype=str)
s = s[(s['TIPO_ISTITUTO'] == 'Ateneo') & (s['CODICE_SPESA'] == '1')]
s['CODICE_ISTITUTO'] = s['CODICE_ISTITUTO'].str[:5]
s['grant_spend'] = to_num(s['SPESA_LAUREA']).fillna(0)
# group by uni AND region, otherwise unis with campus in 2 regions get the money counted twice
s = s.groupby(['CODICE_ISTITUTO', 'NOME_REGIONE'])['grant_spend'].sum().reset_index()

wide = wide.merge(s, on=['CODICE_ISTITUTO', 'NOME_REGIONE'], how='left')
wide = wide.rename(columns={'CODICE_ISTITUTO': 'uni_code', 'NOME_REGIONE': 'region_name'})
wide.columns.name = None

# some unis appear in 2 regions (different agencies) - fine, we keep both rows
num_cols = [c for c in wide.columns if c not in ('uni_code', 'region_name')]
wide[num_cols] = wide[num_cols].fillna(0).astype(int)

unis = pd.read_csv(f'{CLEAN}/universities.csv', dtype={'uni_code': str})
print('dsu unis not in our uni table:', sorted(set(wide['uni_code']) - set(unis['uni_code'])))
wide = wide[wide['uni_code'].isin(unis['uni_code'])]

# region names are written different from the police file ("Emilia-Romagna" vs "Emilia Romagna")
# so we match on the normalized name and save region_id instead of the name
reg = pd.read_csv(f'{CLEAN}/regions.csv')
reg['k'] = reg['region_name'].map(norm)
wide['k'] = wide['region_name'].map(norm)
wide = wide.merge(reg[['k', 'region_id']], on='k', how='left')
print('regions not matched:', wide[wide['region_id'].isna()]['region_name'].unique())
wide.drop(columns=['k']).to_csv(f'{CLEAN}/scholarships.csv', index=False)

# quick check by region
r = wide.groupby('region_name')[['eligible', 'grants', 'grants_extra_eu', 'grant_spend']].sum()
r['coverage'] = (r['grants'] / r['eligible']).round(3)
r['avg_grant'] = (r['grant_spend'] / r['grants']).round(0)
print(r.sort_values('avg_grant').to_string())
