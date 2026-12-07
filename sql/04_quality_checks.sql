-- data quality checks. every query should return 0 rows (or the number in the comment)

-- 1. courses pointing to a city/uni that doesnt exist (FK should stop this, but check anyway)
select 'orphan courses' as check_name, count(*) from courses c
left join cities ci using (city_id) where ci.city_id is null;

-- 2. every province has crime data
select 'provinces without crime' as check_name, count(*) from provinces p
left join crime_stats c on c.province_code = p.province_code and c.year = 2024
where c.province_code is null;

-- 3. crime rates in a sane range (italy is around 3000-7000 per 100k)
select 'weird crime rate' as check_name, count(*) from crime_stats
where crime_rate not between 1000 and 10000;

-- 4. grants cant be more than eligible students
select 'grants > eligible' as check_name, count(*) from scholarships where grants > eligible;

-- 5. international students cant be more than all students
select 'intl > students' as check_name, count(*) from universities where intl_students > students;

-- 6. population totals: should be ~59 million
select 'italy population (expect ~59M)' as check_name, sum(population) from provinces;

-- 7. cities in the index without rent (should be 0 once OMI is loaded)
select 'index cities without rent' as check_name, count(*) from v_city_metrics where rent_room_month is null;

-- 8. rent in a sane range (eur per m2 per month)
select 'weird rent' as check_name, count(*) from rent_quotes
where rent_min_m2 <= 0 or rent_max_m2 > 60 or rent_min_m2 > rent_max_m2;
