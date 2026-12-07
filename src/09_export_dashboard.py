# exports the final views to csv (for the dashboard + so people can see results without the db)

import os
import warnings
import pandas as pd
import psycopg2
from dotenv import load_dotenv
from utils import ROOT

warnings.filterwarnings('ignore')   # pandas wants sqlalchemy, psycopg2 works fine
load_dotenv(os.path.join(ROOT, '.env'))
conn = psycopg2.connect(os.environ['DATABASE_URL'])
out = os.path.join(ROOT, 'data', 'dashboard')

queries = {
    'city_metrics': 'select * from v_city_metrics order by city_name',
    # main file for tableau: metrics + the 4 scores (weights are applied in tableau with sliders)
    'city_scores': '''
        select s.*, r.rank_in_profile as rank_balanced, v.quality_score, v.best_value
        from v_city_scores s
        join v_city_ranking r on r.city_id = s.city_id and r.profile = 'balanced'
        join v_value_frontier v on v.city_id = s.city_id
        order by r.rank_in_profile''',
    # the extra tables only have city_id + their own columns. city name, scores etc are in city_scores.
    # (first version repeated them -> tableau showed 2 "Livability Score" and 3 "City Name" fields)
    'city_ranking': '''
        select profile, city_id, livability_score as profile_score, rank_in_profile
        from v_city_ranking order by profile, rank_in_profile''',
    'rank_sensitivity': 'select * from v_rank_sensitivity order by rank_balanced',
    'index_weights': 'select * from index_weights order by profile, dimension',
    # english courses per city and subject area (for the "what can i study" page)
    'courses_by_city': '''
        select c.city_id, c.field,
               case c.degree_type
                    when 'Laurea' then 'Bachelor (3 years)'
                    when 'Laurea Magistrale' then 'Master (2 years)'
                    else 'Single-cycle Master (5-6 years)' end as degree_level,
               c.language, count(*) as n_courses
        from courses c
        where c.city_id in (select city_id from v_city_metrics)
        group by 1, 2, 3, 4
        order by 1, 2''',
    'rent_trend': '''
        select r.city_id, r.semester,
               round(avg((rent_min_m2 + rent_max_m2) / 2), 2) as rent_m2
        from rent_quotes r
        where r.zone_type in ('Centrale', 'Semicentrale')
          and r.city_id in (select city_id from v_city_metrics)
        group by 1, 2
        order by 1, 2''',
}

for name, q in queries.items():
    df = pd.read_sql(q, conn)
    score_cols = [c for c in df.columns if c.endswith('_score')]
    df[score_cols] = df[score_cols].astype(float).round(4)   # keep precision, tableau recalculates the rank
    df.to_csv(os.path.join(out, f'{name}.csv'), index=False)
    print(name, len(df))
conn.close()
