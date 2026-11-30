# Rushikesh: decision tree, distributed and real time

**Rushikesh Maddewad (202502040037)** · Parts I, D, E · You run the demo and close the presentation.

## The whole project in 5 lines

1. **Aryan:** we cleaned the Chicago inspection data and explored it with charts.
2. **Omkar:** we stored it in a data warehouse (star schema) and asked questions with OLAP.
3. **Vishwaraj:** regression predicts violations; association rules find things that happen together.
4. **Rushikesh:** decision tree predicts fails; Citus spreads the data over 3 servers; Kafka → Spark → ClickHouse → Grafana shows it live.
5. **Result:** 23% of inspections fail, falling from 25% to 21%; complaint inspections fail most.

## Your part in short

- **Decision tree:** predicts **will this inspection fail?** AUC **0.635**, catches **61%** of fails. Best clue: **previous inspection failed**.
- **Distributed (Citus):** same warehouse on **3 servers**, fact table split into **32 shards**. **25 of 25** answers identical to one server.
- **Real time:** inspections replayed as live events: **Kafka → Spark → ClickHouse → Grafana**. 3,647 events, all **24 broken** ones caught, ~**1.8 s** delay.

## Words to know

| Word | Meaning |
|---|---|
| Decision tree | A model made of yes/no questions |
| Gini index | How mixed a group is: 0 = all same, 0.5 = half fail / half pass |
| ROC-AUC | How well the model ranks fails above passes (0.5 = random, 1 = perfect) |
| Recall / precision | Share of real fails we catch / share of our "fail" warnings that are right |
| Shard | One piece of a table stored on one server |
| Coordinator / worker | Citus server that receives the query / servers that hold the data |
| Kafka | A queue that holds events until they are read |
| Spark Streaming | Reads new events every 2 seconds and checks them |
| ClickHouse / Grafana | Fast database for live data / live dashboard |

## 1. Decision tree

![Decision tree step by step](../../images/diagrams/flow_tree.svg)

1. **Target:** Fail = 1, Pass or Conditional = 0 (about 23% fail).
2. **Split by time:** train 2022-23, tune on 2024, test once on 2025.
3. **Tried 420 settings**; best on 2024: **Gini, depth 8, at least 200 inspections per leaf**.
4. **Cut-off 0.217** instead of 0.5: at 0.5 the tree almost never says "fail" (catches 4%).
5. **Method:** scikit-learn's `DecisionTreeClassifier`, which is **CART** (binary yes/no splits, Gini).

**How Gini picks the first question:** all training rows: 23.8% fail → Gini **0.363**. Split on "previous result = Fail" → Gini **0.356**. That drop (0.0066) is the biggest of all questions, so it is asked first.

| Result on 2025 | Value |
|---|---|
| ROC-AUC | **0.635** (random = 0.5) |
| Recall (fails caught) | **61%** (2,071 of 3,391) |
| Precision (warnings correct) | 29% |
| Accuracy | 60% (lower than "always pass" 79%, but that catches 0 fails) |

- **Most important inputs:** previous result = Fail, complaint inspection, previous violations, days since last visit.
- **Riskiest path:** not a previous fail + complaint + more than 6 previous violations + 147+ days since last visit → **58% fail**.

## 2. Distributed warehouse (Citus)

![Citus step by step](../../images/diagrams/flow_citus.svg)

- **3 PostgreSQL servers:** coordinator (5440) + 2 workers (5441, 5442), on one laptop, no Docker.
- **Fact table** split by **facility_key** into 32 shards (16 per worker). It spreads evenly; date and location did not.
- **Small tables** = **reference tables**: a full copy on every worker, so joins stay local.
- **Test:** same 5 queries on 1 server and on Citus, from 61,737 up to 2 million rows.
- **Result:** answers **identical (25/25)**. Citus is **slower on small data** (extra coordination), **faster on big data** (at 2 million rows, 4 of 5 queries faster, up to 2×).

## 3. Real-time warehouse

![Real-time step by step](../../images/diagrams/flow_stream.svg)

- **Producer** replays Oct-Dec 2025 inspections as events (the city has no live feed, so we simulate it), with 1 broken test event every 150.
- **Kafka** holds the events. **Spark** reads them every 2 s and checks them.
- Good events → **ClickHouse** `inspection_events`; broken → `invalid_events` with the reason.
- **Grafana** refreshes every 5 s: inspections, fails, top types, risk, ZIP alerts, pipeline health.
- **Result:** 3,647 valid events, **24 of 24** broken caught (8 bad JSON, 8 bad result, 8 bad count), ~1.8 s from send to dashboard.

## Why this method and not another

| We chose | Instead of | Why |
|---|---|---|
| Decision tree (CART) | logistic regression, random forest | required by the brief; readable yes/no rules |
| Gini index | entropy | sklearn default, faster, almost the same splits |
| ROC-AUC to tune | accuracy | only 23% fail: "always pass" is 79% accurate but useless |
| Cut-off 0.217 | 0.5 | at 0.5 only 4% of fails are caught |
| Time split (train / tune / test) | random split | never learn from the future |
| facility_key as Citus key | location_key, date_key | 17,083 values, even shards; location and date were skewed |
| Reference tables for dimensions | distributing them | small tables copied everywhere → joins stay local |
| Kafka | Spark reading files | keeps events safely, Spark can restart without losing any |
| ClickHouse | PostgreSQL for live data | column store, fast totals for dashboards |
| Replay simulation | claiming live data | the city publishes a historical file; the brief says label it |

## Notebook output screenshots

![Notebook 09: final scores on 2025](../../images/notebook_shots/r2_final_scores.png)

> Baseline 78.9% accurate with 0 fails caught; tree at 0.217: recall 61%, precision 29%, AUC 0.635.

![Notebook 09: confusion matrices and ROC](../../images/notebook_shots/r3_confusion_roc.png)

> Left: cut-off 0.5 catches 131 fails. Middle: cut-off 0.217 catches 2,071. Right: ROC curve, AUC 0.635.

![Notebook 09: the tree](../../images/notebook_shots/r5_tree.png)

> First question at the top: previous result = Fail. Each box shows Gini, samples and the class.

![Notebook 09: Gini by hand](../../images/notebook_shots/r6_gini_by_hand.png)

> Root Gini 0.3626 → 0.3560 after the first split; matches the trained tree.

![Citus: shards per worker](../../images/query_shots/CITUS_shards.png)

> 16 shards on each worker, about 95 MB each.

![ClickHouse: rejected events](../../images/query_shots/CH_rejected.png)

> 8 + 8 + 8 = all 24 broken test events caught, with the reason.

## How it helps

- **Tree:** ranks places by fail risk, so inspectors visit the riskiest first.
- **Citus:** shows how the warehouse can grow when one server is not enough.
- **Real time:** live monitoring and alerts as inspections happen.
- **Recommendation:** use the **batch warehouse** as the main system (data is small); add **real time** for live monitoring and **Citus** only when data outgrows one server.

## Questions and answers

1. **What does the tree predict?** Whether an inspection will fail (yes/no).
2. **Which method?** CART, through scikit-learn's DecisionTreeClassifier, with the Gini index.
3. **What is Gini?** How mixed a group is. The tree picks the question that lowers Gini most.
4. **First question of the tree?** Did the previous inspection fail?
5. **Why depth 8 and 200 per leaf?** Best score on 2024. Deeper trees memorise the training data (overfitting).
6. **What is overfitting?** Doing well on training data but badly on new data.
7. **Why cut-off 0.217?** At 0.5 it catches only 4% of fails; at 0.217 it catches 61%.
8. **Why is accuracy only 60%?** Saying "pass" always gives 79% but finds no fails. Catching fails matters more.
9. **What does AUC 0.635 mean?** Better than random (0.5), but not strong.
10. **Read the confusion matrix.** 2,071 fails caught, 1,320 missed, 5,093 false alarms, 7,568 correct passes.
11. **What is a distributed database?** One database spread over several servers.
12. **What does the coordinator do?** Splits the query, sends it to workers, merges the answers.
13. **Why facility_key as the key?** 17,084 values, rows spread evenly over the 32 shards.
14. **What is a reference table?** A small table copied to every worker so joins stay local.
15. **Was Citus faster?** Slower on small data, faster on big data; answers always the same.
16. **Did you use Docker?** No. Everything runs directly in WSL Ubuntu.
17. **Why Kafka?** It holds events safely until Spark reads them; nothing is lost.
18. **What does Spark do?** Every 2 s it reads new events, checks them, writes good and bad ones to ClickHouse.
19. **Why ClickHouse?** A column database that totals millions of rows very fast, good for live dashboards.
20. **Is the stream really live?** It is a replay of real 2025 inspections, clearly marked as a simulation.
21. **Why a decision tree and not logistic regression?** The brief asks for it, and a tree gives rules an inspector can read.
22. **Why Gini and not entropy?** Default in scikit-learn, quicker to compute, nearly identical splits.
23. **Why ROC-AUC and not accuracy?** Fails are only 23%; accuracy rewards always saying "pass".
24. **Why not Power BI?** Licence and Windows-only Desktop; our HTML dashboard is free, built from the warehouse by code, and opens anywhere.
25. **Why not Docker?** Native services in WSL use less memory on a laptop and start with one script.

## Viva script (about 1.5 minutes)

> I am Rushikesh. My part is the **decision tree**, the **distributed** warehouse and the **real-time** system.
>
> The **decision tree** predicts whether an inspection **will fail**. It uses **CART with the Gini index**: at each step it asks the yes/no question that makes the groups least mixed. Its first question is **"did the previous inspection fail?"**. We tuned it on 2024 and tested on 2025: **AUC 0.635**, and it catches **61% of fails**.
>
> For the **distributed** part we used **Citus** on 3 servers. The fact table is split into **32 shards** by facility, and small tables are copied to every server. All **25 test answers were identical**; Citus is slower on small data and faster on big data.
>
> For **real time**, we replay inspections as events. **Kafka** holds them, **Spark** checks them every 2 seconds, **ClickHouse** stores them and **Grafana** shows them live. All **24 broken events were caught**.
>
> To conclude: the batch warehouse is enough for this data size; real time and Citus are ready when the city needs them. Thank you.
