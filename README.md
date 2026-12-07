# Italy Student Livability Index

Where in Italy should a international student study to get the best life for the money?

There is alot of "best cities for students" lists online, but I couldn't find one that compares cost, safety, english courses and scholarships together with real numbers. So I built one myself, using only official open data.

I compared **68 cities** (every city with at least 10 in-person degree courses and at least one course fully taught in english).

**Interactive dashboard: [Italy Student Livability Index on Tableau Public](https://public.tableau.com/app/profile/oiatullokh.karimov/viz/ItalyStudentLivabilityIndex/FindyourCity)**

[![Find your City dashboard](tableau/screenshots/1_find_your_city.png)](https://public.tableau.com/app/profile/oiatullokh.karimov/viz/ItalyStudentLivabilityIndex/FindyourCity)

## Main findings

1. **Camerino (Marche) is #1 in all 4 student profiles.** Its a small town, but its cheap (~€7,650/year with everything included), safe, has 7 english-taught degrees and almost 18% of the students are international. After it come Messina, Rende (Unical), Catania and L'Aquila.
2. **More choice costs more.** Cities with more english courses have also higher rent (correlation 0.75) and more street crime (0.58). Milan has 107 english courses but it costs about **2x Camerino** (€15,600 vs €7,650 a year).
3. **If you want a big university with lot of english courses**, Turin, Padova and Trento are the best compromise: 20-40+ english courses for around €10-10,700 per year. Trento is the safest of the big ones.
4. **13 cities are "best value"**: no other city is at least €500/year cheaper *and* clearly better on safety, english offer and support at the same time. For the other 55 cities there is always a better deal somewhere. Trento and Bolzano are the only expensive cities in this group, Milan, Rome and Bologna are not in it.
5. **With the student visa minimum (€10,179.85/year) you can live in 41 of 68 cities**, but not in Milan, Rome, Bologna, Florence or Venice.
6. **Scholarships (DSU) don't really make the difference anymore.** In 2024/25 almost 100% of eligible students actually got the grant, in every region (before the PNRR money a lot of them were "idonei non beneficiari"). What really changes between regions is the chance to get a **dorm place**: 17% in Campania vs 69% in Trentino.

## So where should you go? (my recomendations)

It depends what kind of student you are, so here is what I would tell a friend:

- **Tight budget**: Camerino, Catania, L'Aquila, Rende or Messina. All of them are under €8,500 a year and they are the top 5 for the budget profile. If you get the DSU grant (min €7,171 for students from out of town) it covers almost the whole year there.
- **You want a big uni with lot of english courses**: Padova (42 english degrees), Turin (33) or Trento (23), all around €10,100-10,700 a year. If safety matters to you pick Trento, its much safer than the other two.
- **Something in the middle**: Bari (14 english degrees) and Ancona (10). Still under €9,400 a year and both are "best value" cities.
- **You need a dorm place**: look at Trentino (69% of eligible students get one), Calabria (65%) and Puglia (60%). Dont count on a dorm in Campania, Lazio or Sicily, there its less then 1 in 5.
- **Milan, Rome or Bologna**: only if your course is really only there. Plan €12,000-15,600 a year, thats above the visa minimum, and together with Florence and Venice they have the most street crime in my data (but read the limitations, tourists make this worse).

And always check the regional call (bando) of the year, the rules and amounts change.

## Dashboard

3 pages, all on [Tableau Public](https://public.tableau.com/app/profile/oiatullokh.karimov/viz/ItalyStudentLivabilityIndex/FindyourCity):

1. **Find your City** - move the sliders (cost, safety, english courses, dorms) and the map and the top 15 changes. Click on a city to see its numbers.
2. **The trade-offs** - best value cities, rent vs crime, what a year costs compared to the visa minimum, and how the top 10 change for each type of student.
3. **Study in English** - where you can study your subject in english and how livable is that city.

The score in Tableau use the same formula as the SQL view. I checked it, with the default weights the ranking is the same as in `v_city_ranking`.

![The trade-offs](tableau/screenshots/2_the_trade_offs.png)

![Study in English](tableau/screenshots/3_study_in_english.png)

## How the index works

4 scores, each one from 0 (worst of the 68) to 100 (best):

| score | what goes in | source |
|---|---|---|
| Cost | room rent + living costs + university fees, per year | Agenzia Entrate OMI, ISTAT, MUR USTAT |
| Safety | "street crimes" per 100k people (assault, robbery, pickpocketing, burglary, sexual violence…) | Ministero dell'Interno + ISTAT |
| Academic | english-taught courses (70%) + share of international students (30%) | MUR USTAT |
| Support | chance to get a dorm place (70%) + grant coverage (30%) | MUR USTAT (DSU) |

Then its a weighted average. The weights depends on what kind of student you are:

| profile | cost | safety | academic | support |
|---|---|---|---|---|
| balanced | 40% | 20% | 30% | 10% |
| budget | 60% | 15% | 15% | 10% |
| safety first | 25% | 45% | 20% | 10% |
| academic first | 20% | 15% | 55% | 10% |

The weights are in a table in the database (`index_weights`), so you can change them and run it again. `v_rank_sensitivity` shows how much a city moves between profiles. Camerino doesnt move at all, Foggia jumps from #7 (budget) to #52 (academic).

I used `percent_rank()` and not min-max scaling, because Milan and Rome are huge outliers (107 and 70 english courses) and with min-max all the other cities would get almost 0.

## Data sources

| data | source | year |
|---|---|---|
| degree courses + teaching language | MUR - USTAT open data (offerta formativa) | 2025/26 |
| students, international students | MUR - USTAT | 2025/26 |
| average university fees | MUR - USTAT (contribuzione studentesca) | 2024/25 |
| DSU scholarships and dorms | MUR - USTAT (diritto allo studio) | 2024/25 |
| scholarship rules (ISEE max, min grant) | MUR decrees n. 175 and 176 / 2026 | 2026/27 |
| crimes reported | Ministero dell'Interno - Dipartimento della Pubblica Sicurezza | 2024 |
| population | ISTAT | 1 Jan 2025 |
| price levels by region | ISTAT spatial price indices (experimental) | 2022 |
| rent | Agenzia delle Entrate – OMI (CC BY 4.0) | 2025 S2, 2026 S1 |
| city coordinates | © OpenStreetMap contributors (Nominatim, ODbL) | 2026 |

## Project structure

```
src/              python scripts, run them in order (01 -> 09)
sql/              schema, index logic, data quality checks
notebooks/        exploration
data/raw/         original files
data/clean/       cleaned tables (what goes in the db)
data/dashboard/   final results as csv
tableau/          the tableau workbook (.twbx) + screenshots
```

Database: Postgres on Supabase. Tables: `regions → provinces → cities → courses ← universities`, plus `crime_stats`, `scholarships`, `rent_quotes`, `national_parameters`.

## How to run it

```bash
pip install -r requirements.txt
cp .env.example .env            # put your database url inside
cd src
python 01_download.py           # crime xlsx and OMI rent you download by hand (see below)
python 02_cities_provinces.py
python 03_universities_courses.py
python 04_safety.py
python 05_scholarships.py
python 06_price_levels.py
python 08_rent.py
python 08b_city_coords.py       # lat/lon from openstreetmap, for the map
python run_sql.py ../sql/01_schema.sql
python 07_load_db.py
python run_sql.py ../sql/02_city_metrics.sql
python run_sql.py ../sql/03_index.sql
python run_sql.py ../sql/04_quality_checks.sql
python run_sql.py ../sql/05_value_frontier.sql
python 09_export_dashboard.py
```

Files you have to download by hand:
- crime: Ministero dell'Interno "delittuosità" excel by province → `data/raw/crime/`
- rent: Agenzia Entrate reserved area → Forniture dati OMI → Quotazioni, whole Italy → unzip in `data/raw/omi/`

## Data cleaning problems I had to solve

- **Same place, different names**: "Forlì - Cesena" vs "Forlì-Cesena", "Bolzano" vs "Bolzano/Bozen", "FORLI'" vs "Forlì". I wrote a `norm()` function (lowercase, no accents, no dashes) plus a small manual list, and after the matching I only use ISTAT codes.
- **OMI uses old city codes** (Monza is still in Milan province there), so I matched on the cadastral code instead (Monza = F704) with the ISTAT list of comuni.
- **Sardinia**: the police still uses the old 4 provinces, so the crimes of "Cagliari" also cover "Sud Sardegna". I added the 2 populations together.
- **Double counting**: universities with campuses in 2 regions had their scholarship money counted twice (Molise showed €15k per grant, wich is impossible). Fixed it by grouping by university AND region.
- **Missing values**: USTAT uses 'N' for missing and had few negative counts. Those became NULL, not 0. Also NULLs sort last in Postgres, so a city with no data would get the best "dorm" score, thats why I coalesce them.

## Limitations (please read this)

- **Crime is per province, not per city**, and its divided by residents only. Tourist cities (Florence, Venice, Rome) look worse because tourists get pickpocketed too.
- **OMI rents are lower then what you see on websites right now.** OMI is based on real contracts and its slower than the market, especially in Milan and Bologna. The order between cities should be ok, but the euro amounts are on the low side.
- Living costs: €450/month at average italian prices, adjusted with the ISTAT regional price index. This is my assumption, its written in the `national_parameters` table.
- A room = 30 m² of rent (90 m² flat / 3 people). Also an assumption.
- Some "cities" are actually campus towns: Fisciano (Uni Salerno), Rende (Unical), Legnaro (Padova agriculture), Dalmine (Bergamo engineering). Students often live in the bigger town nearby.
- "Academic" only measures the english offer and international students, not quality or rankings. Maybe in v2.
- The DSU data is 2024/25 and rules can change by region. Check the regional call (bando) before you decide anything.

## Next steps

- [x] Tableau dashboard
- [ ] monthly rent monitor with GitHub Actions
- [ ] add university rankings to the academic score
