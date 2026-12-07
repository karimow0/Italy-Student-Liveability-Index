-- schema for the italy student livability db (postgres / supabase)
-- i gotta run this first. order matters because of foreign keys

drop table if exists rent_quotes, scholarships, courses, universities, cities,
    crime_stats, provinces, regions, national_parameters cascade;

create table regions (
    region_id    smallint primary key,
    region_name  text not null unique
);

create table provinces (
    province_code  char(3) primary key,      -- istat code
    province_name  text not null,
    region_id      smallint not null references regions(region_id),
    population     integer not null check (population > 0),   -- 1 jan 2025
    price_index    numeric(5,1)               -- istat spatial price index 2022, italy = 100
);

-- one row per province per year, so we can add 2025 later without changing the table
create table crime_stats (
    province_code      char(3) references provinces(province_code),
    year               smallint,
    total_crimes       integer,
    street_crimes      integer,               -- assault, robbery, pickpocket, burglary, sexual violence...
    crime_rate         numeric(8,1),          -- per 100k people
    street_crime_rate  numeric(8,1),
    primary key (province_code, year)
);

create table cities (
    city_id        char(6) primary key,       -- istat comune code
    city_name      text not null,
    province_code  char(3) not null references provinces(province_code),
    population     integer,
    lat            numeric(8,5),              -- from openstreetmap, only for cities in the index (map)
    lon            numeric(8,5)
);

create table universities (
    uni_code        char(5) primary key,      -- ustat / mur code
    uni_name        text not null,
    short_name      text,
    uni_kind        text,
    uni_type        text check (uni_type in ('Public', 'Private')),
    hq_city         text,
    students        integer,                  -- enrolled 2025/26
    intl_students   integer,                  -- international enrolled 2025/26
    avg_fee_paying  numeric(9,2)              -- avg yearly fee of students who pay (2024/25)
);

create table courses (
    course_id      serial primary key,
    uni_code       char(5) not null references universities(uni_code),
    city_id        char(6) not null references cities(city_id),
    course_name    text not null,
    degree_type    text,                      -- Laurea / Magistrale / Ciclo unico
    class_code     text,
    class_name     text,
    area           text,
    field          text,                      -- subject group in english (15 groups)
    language       text check (language in ('Italian', 'English', 'Mixed')),
    access         text,
    teaching_mode  text,
    academic_year  text default '2025/26'
);

-- dsu scholarships per university and region (a uni can be in 2 regions)
create table scholarships (
    uni_code                char(5) references universities(uni_code),
    region_id               smallint references regions(region_id),
    academic_year           text,
    applications            integer,
    eligible                integer,
    grants                  integer,
    applications_extra_eu   integer,
    eligible_extra_eu       integer,
    grants_extra_eu         integer,
    grant_spend             numeric(14,2),    -- eur, calendar year 2024
    housing_applications    integer,
    housing_places          integer,
    primary key (uni_code, region_id, academic_year)
);

create table national_parameters (
    parameter      text primary key,
    value          numeric(12,2) not null,
    unit           text,
    academic_year  text,
    source         text
);

-- rent from agenzia entrate OMI 
create table rent_quotes (
    city_id        char(6) references cities(city_id),
    semester       text,                      -- e.g. 2026_S1
    zone_code      text,                      -- omi zone inside the city
    zone_type      text,                      -- centrale, semicentrale, periferica...
    rent_min_m2    numeric(6,2),              -- eur per m2 per month
    rent_max_m2    numeric(6,2),
    primary key (city_id, semester, zone_code)
);

create index on courses (city_id);
create index on courses (uni_code);
create index on cities (province_code);

-- supabase exposes the public schema through its web API.
-- we have to turn on row level security with no policies = nobody can read/write through the API.
-- power bi and our python scripts connect directly to postgres so they still work.
alter table regions enable row level security;
alter table provinces enable row level security;
alter table crime_stats enable row level security;
alter table cities enable row level security;
alter table universities enable row level security;
alter table courses enable row level security;
alter table scholarships enable row level security;
alter table national_parameters enable row level security;
alter table rent_quotes enable row level security;
