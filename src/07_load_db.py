# loads the clean csv files into postgres (supabase)
# needs DATABASE_URL in .env  (see .env.example)
# run sql/01_schema.sql before this one

import os
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv
from utils import CLEAN, RAW

load_dotenv()
conn = psycopg2.connect(os.environ['DATABASE_URL'])
cur = conn.cursor()


def load(table, df):
    # replace NaN with None so postgres gets NULL
    df = df.astype(object).where(pd.notna(df), None)
    cur.execute(f'truncate {table} cascade')
    cols = ','.join(df.columns)
    execute_values(cur, f'insert into {table} ({cols}) values %s', df.values.tolist())
    print(f'{table}: {len(df)} rows')


def read(name):
    return pd.read_csv(f'{CLEAN}/{name}.csv', dtype=str)


regions = read('regions')
provinces = read('provinces').merge(read('province_price_index'), on='province_code', how='left')
crime = read('province_crime').assign(year=2024)
cities = read('cities_all').drop(columns=['n_courses'])
# coordinates for the map (script 08b), left join because small cities dont have them
cities = cities.merge(pd.read_csv(f'{RAW}/manual/city_coords.csv', dtype=str), on='city_id', how='left')
unis = read('universities')
courses = read('courses').assign(academic_year='2025/26')
sch = read('scholarships').drop(columns=['region_name'])
sch['academic_year'] = '2024/25'
params = pd.read_csv(f'{RAW}/manual/national_parameters.csv', dtype=str)
rent = read('rent_quotes')

# order matters (foreign keys)
load('regions', regions)
load('provinces', provinces)
load('crime_stats', crime)
load('cities', cities)
load('universities', unis)
load('courses', courses)
load('scholarships', sch)
load('national_parameters', params)
load('rent_quotes', rent)

conn.commit()
conn.close()
print('done')
