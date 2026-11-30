# Aryan: the data, cleaning and charts

**Aryan Tandale (202502040013)** · Part A · You open the presentation and explain the data.

## The whole project in 5 lines

1. **Aryan:** we cleaned the Chicago inspection data and explored it with charts.
2. **Omkar:** we stored it in a data warehouse (star schema) and asked questions with OLAP.
3. **Vishwaraj:** regression predicts violations; association rules find things that happen together.
4. **Rushikesh:** decision tree predicts fails; Citus spreads the data over 3 servers; Kafka → Spark → ClickHouse → Grafana shows it live.
5. **Result:** 23% of inspections fail, falling from 25% to 21%; complaint inspections fail most.

## Your part in short

- **Data:** every food inspection in Chicago, 2022-2025, from the City of Chicago open data portal. **73,630 rows, 17 columns.**
- **Problem:** duplicates, wrong codes, 217 spellings of place type, visits that were not real inspections.
- **We did:** profile → clean → add new columns → charts (EDA).
- **Result:** **61,737 real inspections** that every other part uses.

## Words to know

| Word | Meaning |
|---|---|
| Profiling | Checking every column first: values, empty cells, mistakes |
| Cleaning | Fixing problems with written rules |
| Derived column | A new column made from others, e.g. *year* from the date |
| EDA | Charts and summaries to understand the data |
| Completed inspection | Result is Pass, Pass with Conditions or Fail |
| Outlier | A value far from the rest, e.g. 40 violations |

## How we did it

![Part A step by step](../../images/diagrams/flow_data.svg)

1. **Download** the file from the city portal (2022-2025).
2. **Profile:** found 29 duplicates, risk code "All", 217 facility spellings, "Out of Business" visits, violations as one long text.
3. **Clean:** removed duplicates; bad codes → "Unknown" (row kept); 217 types → 7 groups; 11,864 non-inspections marked "not completed".
4. **New columns:** violation count (counted from the text), year, month, season, result group, risk group, area.
5. **Check:** 73,630 − 29 = 73,601 clean rows → **61,737 completed inspections**.
6. **EDA:** numbers, categories, time, places and results.

## Why this method and not another

| We chose | Instead of | Why |
|---|---|---|
| Written cleaning rules in code | fixing cells by hand in Excel | repeatable, and every change has a row count |
| Keep bad rows as "Unknown" | deleting them | we don't lose real inspections |
| Mark non-inspections "not completed" | deleting them | they stay in the record but never count as inspections |
| Median and box plots | only the average | violations are skewed; the median is not pulled up by a few huge counts |

## What came out

![Inspections over time](../../images/nb_02_eda_3.png)

> Inspections grow a little each year (14,281 → 16,052). Weekends are empty. Fail rate stays 20-25% every month: no strong season.

- **Fail rate:** 23.1% overall; **24.9% (2022) → 21.1% (2025)**.
- **Violations:** average 3.8, middle value 3, most have 0-5, a few up to 40.
- **Most inspections:** restaurants (70%) and high-risk places (80%).
- **Fails most:** complaint inspections (37.6%).

## How it helps

- Clean, trusted data = correct results in every later part.
- Non-inspections are not counted, so fail rates are right.
- First advice for the city: check complaints first; workload is steady all year.

## Questions and answers

1. **What is the project about?** Finding which food places fail inspections and why, using Chicago data.
2. **Where is the data from?** City of Chicago open data portal, "Food Inspections". Public.
3. **How big?** 73,630 rows, 17 columns.
4. **What is one row?** One inspector visit to one place on one date.
5. **What is profiling?** Checking each column for values, empty cells and mistakes before changing anything.
6. **Why profile first?** So each cleaning rule fixes a real problem.
7. **How many duplicates?** 29. We kept one copy of each.
8. **Why not delete bad rows?** We would lose real inspections. We set the bad value to "Unknown".
9. **What are "not completed" visits?** Out of Business, No Entry, Not Ready: no inspection happened. 11,864 rows.
10. **How did you count violations?** Split the violations text at "\|" and counted the rule numbers.
11. **What is a derived column?** A new column we calculate, like season or violation band.
12. **Why group facility types?** 217 spellings can't be compared; 7 groups can.
13. **What is EDA?** Charts and summaries to understand the data.
14. **Average violations?** 3.8 per inspection; middle value 3.
15. **Did you remove outliers?** No, they are real inspections.
16. **Overall fail rate?** 23.1%.
17. **Is it improving?** Yes, from 24.9% to 21.1%.
18. **Which type fails most?** Complaint inspections, 37.6%.
19. **Tools used?** Python, pandas, matplotlib, seaborn, Jupyter.
20. **Output of your part?** The clean file that goes into the warehouse.

## Viva script (about 1 minute)

> Good morning, Ma'am. Our project is **Food Safety and Restaurant Inspection Analytics**. I am Aryan, with Omkar, Vishwaraj and Rushikesh.
>
> Chicago publishes every food inspection online. We took **2022 to 2025, 73,630 rows**.
>
> My part was the data. We first **checked every column** and found duplicates, wrong codes, 217 spellings of the place type, and visits that were not real inspections.
>
> We **cleaned** it with clear rules and got **61,737 real inspections**.
>
> The charts show **23% of inspections fail**, the fail rate is **falling from 25% to 21%**, and **complaint inspections fail most**.
>
> Omkar will now explain how we stored this data in a warehouse.
