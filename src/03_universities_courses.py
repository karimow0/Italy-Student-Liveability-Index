# universities table + courses table (one row per degree course 2025/26)
# sources: ustat atenei list, enrolled students, international students, avg fees

import pandas as pd
from utils import RAW, CLEAN, norm, to_num

U = f'{RAW}/ustat'

# --- list of universities ---
a = pd.read_csv(f'{U}/atenei.csv', sep=';', encoding='utf-8-sig', dtype=str)
a = a[(a['Status'] == 'A') & (a['Descrizione'].isin(['Università', 'Politecnico', 'Scuola Superiore ad Ordinamento Speciale']))]
a = a.rename(columns={'COD_Ateneo': 'uni_code', 'NomeEsteso': 'uni_name', 'NomeOperativo': 'short_name',
                      'Descrizione': 'uni_kind', 'CITTA': 'hq_city'})
a['uni_type'] = a['StataleLibera'].map({'S': 'Public', 'L': 'Private'})

# --- students enrolled 2025/26 (file is split by sex so we sum) ---
isc = pd.read_csv(f'{U}/iscritti_ateneo.csv', sep=';', encoding='cp1252', dtype=str)
isc = isc[isc['AnnoA'] == '2025/2026']
isc['Iscritti'] = isc['Iscritti'].astype(int)
isc = isc.groupby('AteneoCOD')['Iscritti'].sum().reset_index()
isc['uni_code'] = isc['AteneoCOD'].str.zfill(5)

intl = pd.read_csv(f'{U}/iscritti_internaz_ateneo.csv', sep=';', encoding='cp1252', dtype=str)
intl = intl[intl['AnnoA'] == '2025/2026']
intl['uni_code'] = intl['AteneoCOD'].str.zfill(5)
intl['intl_students'] = intl['Iscritti_Internazionali'].astype(int)

# --- average fee paid (only students who pay, 2024/25) ---
fee = pd.read_csv(f'{U}/contribuzione_media_2025.csv', sep=';', encoding='cp1252', dtype=str)
fee = fee[fee['COD_Ateneo'].str.isnumeric()]   # drop the "Totale Italia" rows
fee['avg_fee_paying'] = to_num(fee['TASSA_MEDIA_PAGANTI_LAUREA'])
fee = fee.rename(columns={'COD_Ateneo': 'uni_code'})

unis = (a.merge(isc[['uni_code', 'Iscritti']], on='uni_code', how='left')
         .merge(intl[['uni_code', 'intl_students']], on='uni_code', how='left')
         .merge(fee[['uni_code', 'avg_fee_paying']], on='uni_code', how='left'))
unis = unis.rename(columns={'Iscritti': 'students'})
# the special schools (normale, sissa...) have no data -> NaN made these float, back to int
unis[['students', 'intl_students']] = unis[['students', 'intl_students']].astype('Int64')

print('unis:', len(unis))
print('missing students:', unis['students'].isna().sum(), '| missing intl:', unis['intl_students'].isna().sum(),
      '| missing fee:', unis['avg_fee_paying'].isna().sum())
print(unis[unis['avg_fee_paying'].isna()]['short_name'].tolist())

# --- courses ---
of = pd.read_csv(f'{U}/offerta_formativa.csv', sep=';', encoding='cp1252', dtype=str)
of = of[of['ANNO'] == '2025']
of = of[~of['DIDATTICA'].isin(['Prevalentemente a distanza', 'Teledidattica'])]
of = of.merge(a[['short_name', 'uni_code']], left_on='Ateneo', right_on='short_name', how='inner')  # inner = drops telematic

cities = pd.read_csv(f'{CLEAN}/cities_all.csv', dtype={'city_id': str, 'province_code': str})
# same matching as script 02
cities['key'] = cities['city_name'].str.split('/').str[0].map(norm)
of['key'] = of['SedeCorso_Comune'].map(norm)
of = of.merge(cities[['key', 'province_code', 'city_id']], on='key', how='left')

print('courses without city:', of['city_id'].isna().sum())  # tor vergata has 2 courses abroad (albania)
of = of.dropna(subset=['city_id'])

# subject group in english (ustat has 15 groups, the 4 "areas" are too broad for a filter)
fields_en = {
    'Medico-Sanitario e Farmaceutico': 'Medicine, Health & Pharmacy',
    'Scientifico': 'Sciences (math, physics, chemistry, biology)',
    "Ingegneria industriale e dell'informazione": 'Engineering (industrial, electronic, management)',
    'Economico': 'Economics & Business',
    'Politico-Sociale e Comunicazione': 'Politics, Social Sciences & Media',
    'Letterario-Umanistico': 'Humanities',
    'Architettura e Ingegneria civile': 'Architecture & Civil Engineering',
    'Agrario-Forestale e Veterinario': 'Agriculture & Veterinary',
    'Arte e Design': 'Art & Design',
    'Linguistico': 'Languages',
    'Giuridico': 'Law',
    'Educazione e Formazione': 'Education',
    'Psicologico': 'Psychology',
    'Informatica e Tecnologie ICT': 'Computer Science & ICT',
    'Scienze motorie e sportive': 'Sport Sciences',
}
of['field'] = of['GruppoDisciplinare'].map(fields_en)
print('courses without english field name:', of['field'].isna().sum())

of['language'] = of['LINGUA'].map(lambda x: 'English' if x == 'Inglese'
                                  else ('Mixed' if 'Inglese' in str(x) else 'Italian'))
courses = of.rename(columns={'Corso': 'course_name', 'TipoCorso': 'degree_type', 'Classe': 'class_code',
                             'NomeClasse': 'class_name', 'Area': 'area', 'ACCESSO': 'access',
                             'DIDATTICA': 'teaching_mode'})
courses = courses[['uni_code', 'city_id', 'course_name', 'degree_type', 'class_code', 'class_name', 'area',
                   'field', 'language', 'access', 'teaching_mode']].drop_duplicates()
print(courses['language'].value_counts())

unis[['uni_code', 'uni_name', 'short_name', 'uni_kind', 'uni_type', 'hq_city', 'students', 'intl_students',
      'avg_fee_paying']].to_csv(f'{CLEAN}/universities.csv', index=False)
courses.to_csv(f'{CLEAN}/courses.csv', index=False)
print(len(courses), 'courses saved')
