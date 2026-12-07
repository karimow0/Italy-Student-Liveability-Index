-- one row per city with all the raw numbers we need for the index
-- cities in the index: at least 10 in-person courses AND at least 1 course fully in english
-- (an international student needs choice + english)

create or replace view v_city_metrics with (security_invoker = true) as
with params as (
    select
        max(value) filter (where parameter = 'living_cost_base')       as living_base,
        max(value) filter (where parameter = 'room_size_m2')           as room_m2,
        max(value) filter (where parameter = 'grant_min_out_of_town')  as grant_amount,
        max(value) filter (where parameter = 'visa_min_means')         as visa_min
    from national_parameters
),
-- courses per city
course_stats as (
    select
        city_id,
        count(*)                                          as n_courses,
        count(*) filter (where language = 'English')      as n_english,
        count(*) filter (where language = 'Mixed')        as n_mixed,
        count(distinct uni_code)                          as n_universities
    from courses
    group by city_id
),
-- each university weighted by how many courses it has in that city
uni_in_city as (
    select c.city_id, u.uni_code, u.uni_type, u.avg_fee_paying, u.students, u.intl_students,
           count(*) as n_courses_here
    from courses c
    join universities u using (uni_code)
    group by c.city_id, u.uni_code, u.uni_type, u.avg_fee_paying, u.students, u.intl_students
),
city_unis as (
    select
        city_id,
        -- fee: public unis only if the city has one (cheapest normal option), else all
        coalesce(
            sum(avg_fee_paying * n_courses_here) filter (where uni_type = 'Public' and avg_fee_paying is not null)
              / nullif(sum(n_courses_here) filter (where uni_type = 'Public' and avg_fee_paying is not null), 0),
            sum(avg_fee_paying * n_courses_here) filter (where avg_fee_paying is not null)
              / nullif(sum(n_courses_here) filter (where avg_fee_paying is not null), 0)
        ) as avg_fee,
        -- share of international students (weighted the same way)
        sum(intl_students::numeric / nullif(students, 0) * n_courses_here)
            / nullif(sum(n_courses_here) filter (where students > 0), 0) as intl_share,
        bool_or(uni_type = 'Public') as has_public_uni
    from uni_in_city
    group by city_id
),
-- scholarships per region (agency level)
region_support as (
    select
        region_id,
        sum(grants)::numeric / nullif(sum(eligible), 0)                     as grant_coverage,
        sum(grants_extra_eu)::numeric / nullif(sum(grants), 0)              as extra_eu_share_grants,
        sum(housing_places)::numeric / nullif(sum(housing_applications), 0) as housing_success,
        sum(grant_spend) / nullif(sum(grants), 0)                           as avg_grant_paid
    from scholarships
    group by region_id
),
-- rent: latest semester, central + semi-central zones (where students look), avg of min and max
rent as (
    select city_id, avg((rent_min_m2 + rent_max_m2) / 2) as rent_m2
    from rent_quotes
    where semester = (select max(semester) from rent_quotes)
      and zone_type in ('Centrale', 'Semicentrale')
    group by city_id
)
select
    ci.city_id,
    ci.city_name,
    p.province_name,
    r.region_name,
    ci.population,
    ci.lat, ci.lon,
    cs.n_courses, cs.n_english, cs.n_mixed, cs.n_universities,
    round(cu.intl_share * 100, 1)                                as intl_share_pct,
    cu.has_public_uni,
    -- safety
    cr.street_crime_rate,
    cr.crime_rate,
    -- support
    round(rs.grant_coverage, 3)                                  as grant_coverage,
    round(rs.housing_success, 3)                                 as housing_success,
    round(rs.extra_eu_share_grants * 100, 1)                     as extra_eu_share_grants_pct,
    round(rs.avg_grant_paid, 0)                                  as avg_grant_paid,
    -- cost (per month and per year)
    round(rt.rent_m2 * pa.room_m2, 0)                            as rent_room_month,
    round(pa.living_base * p.price_index / 100, 0)               as living_month,
    round(cu.avg_fee, 0)                                         as fee_year,
    round(12 * (rt.rent_m2 * pa.room_m2 + pa.living_base * p.price_index / 100) + cu.avg_fee, 0)
                                                                 as cost_year,
    -- with dsu grant: fees are waived for grant winners + you get the grant (times chance of getting it)
    round(12 * (rt.rent_m2 * pa.room_m2 + pa.living_base * p.price_index / 100)
          - pa.grant_amount * rs.grant_coverage, 0)              as cost_year_with_grant,
    pa.visa_min
from cities ci
join course_stats cs  using (city_id)
join provinces p      using (province_code)
join regions r        on r.region_id = p.region_id
left join city_unis cu    using (city_id)
left join crime_stats cr  on cr.province_code = ci.province_code and cr.year = 2024
left join region_support rs on rs.region_id = p.region_id
left join rent rt         using (city_id)
cross join params pa
where cs.n_courses >= 10
  and cs.n_english >= 1;
