# Omkar: the warehouse, loading and OLAP

**Omkar Patil (202502040010)** · Parts B, C, F · You explain where the data is stored and how we ask it questions.

## The whole project in 5 lines

1. **Aryan:** we cleaned the Chicago inspection data and explored it with charts.
2. **Omkar:** we stored it in a data warehouse (star schema) and asked questions with OLAP.
3. **Vishwaraj:** regression predicts violations; association rules find things that happen together.
4. **Rushikesh:** decision tree predicts fails; Citus spreads the data over 3 servers; Kafka → Spark → ClickHouse → Grafana shows it live.
5. **Result:** 23% of inspections fail, falling from 25% to 21%; complaint inspections fail most.

## Your part in short

- **Warehouse:** PostgreSQL with a **star schema**: 1 fact table + 5 dimension tables.
- **Grain:** one fact row = **one completed inspection of one place on one date**.
- **Loading (ETL):** initial load **60,608** rows + incremental load **1,129** rows. **5 checks, all 0.**
- **OLAP:** roll-up, drill-down, slice, dice, pivot. Same answers shown in a 6-page dashboard.

## Words to know

| Word | Meaning |
|---|---|
| Data warehouse | A database built to answer questions over lots of data |
| Fact table | The events with numbers. Ours: one row per inspection |
| Dimension table | Describes the fact: when, which place, what type, what result, where |
| Grain | What one fact row means |
| Surrogate key | A simple number (1, 2, 3…) used to join tables |
| ETL | Extract (read) → Transform (find keys) → Load (insert) |
| Staging | A waiting table before data enters the warehouse |
| OLAP | Viewing the same numbers at different levels and angles |

## How we did it

![Parts B, C, F step by step](../../images/diagrams/flow_warehouse.svg)

1. **Design:** fact table `fact_inspection` (keys + numbers: violation count, fail 0/1). Dimensions: date, facility, inspection type, result, location.
2. **Star vs snowflake:** we built both. Star needs 3 joins instead of 9 and was **about 2× faster**, so we chose star.
3. **Second fact table:** one row per place per year. Two fact tables sharing dimensions = **fact constellation**.
4. **Load:** rows go into **staging**, then one SQL procedure adds new places and inserts facts with their keys.
5. **Initial load** (Jan 2022 – Nov 2025) then **incremental load** (only Dec 2025).
6. **Check:** 5 queries (missing keys, duplicates, lost rows, totals) must all return 0. **Indexes** made searches ~10× faster.

## Why this method and not another

| We chose | Instead of | Why |
|---|---|---|
| Star schema | snowflake | 3 joins instead of 9, about 2× faster, simpler for dashboards |
| Surrogate keys (1, 2, 3…) | names / licence numbers | small numbers join faster and never change |
| Staging + one SQL procedure | inserting straight into the fact | rows are checked first; the load is all-or-nothing |
| Incremental load | reloading everything | only the new month: under 1 second |

## OLAP in one table

| Operation | Meaning | Our example |
|---|---|---|
| Roll-up | go up and add up | month → quarter → year → total |
| Drill-down | go down to detail | facility group → type → one restaurant |
| Slice | fix one dimension | only 2025 |
| Dice | fix two or more | 2025 **and** high risk |
| Pivot | rows become columns | pass, conditional, fail as columns |

Roll-up in SQL: `GROUP BY ROLLUP (year, quarter)` → adds "ALL" rows for the year total.

## What came out

![Star schema](../../images/diagrams/star_schema.svg)

> Fact table in the middle (only keys and numbers), five dimensions around it. The green box is the yearly fact table.

- **Loads:** 60,608 + 1,129 = **61,737** facts; 182 new places in December.
- **Checks:** all 5 returned **0** after both loads.
- **Roll-up 2025:** Q1 had 4,269 inspections, 21.4% failed.
- **Pivot:** passes rose from 8,225 (2022) to 10,380 (2025); fails stayed ~3,500.
- **Business answer:** restaurants have the most inspections, but grocery/retail has a higher fail rate (24.9% vs 22.9%).

## Output screenshots

Your part runs in SQL, so these are real query outputs from the warehouse.

![Load audit](../../images/screens/psql_load_audit.png)

> Batch 1: 72,130 staged → 60,608 facts. Batch 2: 1,471 staged → 1,129 facts, 182 new places.

![Roll-up](../../images/query_shots/R1.png)

> Rows with quarter = ALL are the totals made by ROLLUP.

![Dice](../../images/query_shots/C1.png)

> Several dimensions fixed at once (years, area, facility groups).

![Pivot](../../images/query_shots/P1.png)

> One row per year, one column per result.

## How it helps

- Any business question = one short query, answered in milliseconds.
- A new month loads in under a second, without rebuilding.
- The checks prove the numbers are complete and correct.

## Questions and answers

1. **What is a data warehouse?** A database designed for analysis questions over large data.
2. **Which database?** PostgreSQL.
3. **What is the grain?** One completed inspection of one place on one date.
4. **What is in the fact table?** Keys and numbers only: violation count, fail 0/1, pass 0/1.
5. **What are your dimensions?** Date, facility, inspection type, result, location.
6. **What is a surrogate key?** A simple number the warehouse gives each dimension row for joins.
7. **Why a row with key 0?** It means "Unknown", so rows with missing values are still loaded.
8. **What is a star schema?** One fact table with dimensions around it.
9. **Why star, not snowflake?** 3 joins instead of 9, about 2× faster.
10. **What is a fact constellation?** Two fact tables sharing dimensions.
11. **What is ETL?** Extract, Transform, Load.
12. **What is staging?** A waiting table before the warehouse.
13. **Initial vs incremental load?** First all old data (60,608); later only new data (1,129).
14. **How do you know loading is correct?** 5 checks, all 0.
15. **What is an index?** Like a book index; searches got ~10× faster.
16. **What is OLAP?** Looking at data at different levels: roll-up, drill-down, slice, dice, pivot.
17. **Roll-up vs drill-down?** Roll-up adds up to a higher level; drill-down goes to more detail.
18. **Slice vs dice?** Slice fixes one dimension; dice fixes two or more.
19. **What is pivot?** Turning rows into columns.
20. **What is in the dashboard?** 6 pages of charts made from the warehouse with Python and Plotly.

## Viva script (about 1 minute)

> I am Omkar. My part is the **data warehouse** and **OLAP**.
>
> We stored the data in **PostgreSQL** with a **star schema**. The **fact table** has one row per completed inspection: that is our **grain**. Around it are five **dimensions**: date, facility, inspection type, result and location. Star was about twice as fast as snowflake.
>
> We loaded it with **ETL**: first an **initial load** of 60,608 inspections, then an **incremental load** of 1,129 for December. **Five checks** all returned zero.
>
> With **OLAP** we did **roll-up** (quarter to year), **drill-down** (group to one restaurant), **slice** (only 2025), **dice** (2025 and high risk) and **pivot** (results as columns). The dashboard shows the same results.
>
> Vishwaraj will now explain the models.
