-- "best value" cities = quality vs cost (pareto frontier, with a tolerance)
-- quality = safety + academic + support (balanced weights, without cost)
--
-- strict pareto: a city is dominated if another one is cheaper AND better.
-- problem: camerino is the cheapest-ish AND the best (73.0 vs ancona 72.9) so it dominates
-- everybody and the frontier is just 1-2 cities. a 0.1 point difference is noise, not a real gap.
-- so: a city is "best value" unless another city is CLEARLY better:
--     at least 500 eur/year cheaper AND at least 5 quality points better

create or replace view v_value_frontier with (security_invoker = true) as
with q as (
    select
        city_id, city_name, cost_year,
        (0.20 * safety_score + 0.30 * academic_score + 0.10 * support_score) / 0.60 as quality_score
    from v_city_scores
),
tol as (select 500 as eur, 5 as points)
select
    a.city_id,
    round(a.quality_score, 2) as quality_score,
    not exists (
        select 1 from q b, tol
        where b.cost_year     <= a.cost_year - tol.eur
          and b.quality_score >= a.quality_score + tol.points
    ) as best_value
from q a;
