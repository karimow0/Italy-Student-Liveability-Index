-- the livability index
-- step 1: i turned every metric into a 0-100 score with percent_rank (0 = worst city, 100 = best)
--         percent_rank instead of min-max because rome/milan are huge outliers (150 english courses)
--         and with min-max every other city would be squashed near 0
-- step 2: and combined the 4 scores with weights. weights are in a table so anyone can see/change them
-- step 3: one ranking per student profile = sensitivity analysis

drop table if exists index_weights cascade;
create table index_weights (
    profile    text,
    dimension  text check (dimension in ('cost', 'safety', 'academic', 'support')),
    weight     numeric(3,2),
    primary key (profile, dimension)
);

insert into index_weights values
    ('balanced',       'cost', 0.40), ('balanced',       'safety', 0.20), ('balanced',       'academic', 0.30), ('balanced',       'support', 0.10),
    ('budget',         'cost', 0.60), ('budget',         'safety', 0.15), ('budget',         'academic', 0.15), ('budget',         'support', 0.10),
    ('safety_first',   'cost', 0.25), ('safety_first',   'safety', 0.45), ('safety_first',   'academic', 0.20), ('safety_first',   'support', 0.10),
    ('academic_first', 'cost', 0.20), ('academic_first', 'safety', 0.15), ('academic_first', 'academic', 0.55), ('academic_first', 'support', 0.10);

alter table index_weights enable row level security;   -- same as the other tables (see 01_schema)

drop view if exists v_rank_sensitivity, v_city_ranking, v_city_index, v_city_scores;

create or replace view v_city_scores with (security_invoker = true) as
with s as (
    select
        m.*,
        -- cost: cheaper = better, so 1 - rank
        -- we use cost WITHOUT grant: most international students wont get the dsu grant,
        -- so this is the safe number. the with-grant cost is shown in the dashboard as a scenario
        -- (percent_rank gives double precision, we cast to numeric so round() works later)
        (100 * (1 - percent_rank() over (order by cost_year)))::numeric  as cost_score,
        (100 * (1 - percent_rank() over (order by street_crime_rate)))::numeric     as safety_score,
        -- academic: english courses (more choice) + share of international students (community)
        (100 * (0.7 * percent_rank() over (order by n_english)
             + 0.3 * percent_rank() over (order by intl_share_pct)))::numeric as academic_score,
        -- support: chance of a dorm place + grant coverage
        -- careful: NULLs go LAST in order by, so a city with missing housing data would get the
        -- BEST rank. coalesce to 0 = "no info, no points" (only molise has this problem)
        (100 * (0.7 * percent_rank() over (order by coalesce(housing_success, 0))
             + 0.3 * percent_rank() over (order by coalesce(grant_coverage, 0))))::numeric as support_score
    from v_city_metrics m
    where cost_year is not null     -- no rent data = cant score cost
)
select * from s;

create or replace view v_city_index with (security_invoker = true) as
select
    w.profile,
    s.city_id, s.city_name, s.region_name,
    round(s.cost_score, 1)     as cost_score,
    round(s.safety_score, 1)   as safety_score,
    round(s.academic_score, 1) as academic_score,
    round(s.support_score, 1)  as support_score,
    sum(case w.dimension
            when 'cost'     then s.cost_score
            when 'safety'   then s.safety_score
            when 'academic' then s.academic_score
            when 'support'  then s.support_score end * w.weight) as livability_raw
from v_city_scores s
cross join index_weights w
group by w.profile, s.city_id, s.city_name, s.region_name, s.cost_score, s.safety_score, s.academic_score, s.support_score;

-- final ranking per profile
-- rank on the exact score, round only for showing it
-- (first version rounded before ranking -> fake ties, e.g. perugia and fisciano both 63.8)
create or replace view v_city_ranking with (security_invoker = true) as
select
    profile, city_id, city_name, region_name,
    cost_score, safety_score, academic_score, support_score,
    round(livability_raw, 1) as livability_score,
    rank() over (partition by profile order by livability_raw desc) as rank_in_profile
from v_city_index;

-- sensitivity: how stable is each city's rank across the 4 profiles?
-- small spread = city is good (or bad) no matter what the student cares about
create or replace view v_rank_sensitivity with (security_invoker = true) as
select
    city_name,
    region_name,
    min(rank_in_profile) filter (where profile = 'balanced')       as rank_balanced,
    min(rank_in_profile) filter (where profile = 'budget')         as rank_budget,
    min(rank_in_profile) filter (where profile = 'safety_first')   as rank_safety_first,
    min(rank_in_profile) filter (where profile = 'academic_first') as rank_academic_first,
    max(rank_in_profile) - min(rank_in_profile)                    as rank_spread
from v_city_ranking
group by city_name, region_name;
