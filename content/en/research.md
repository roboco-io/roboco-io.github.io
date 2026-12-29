---
title: "Research"
description: "ROBOCO compared Korean performance on self-hosted Qwen4, five coding agents, formal verification methods, and ten programming languages. Explore our AI and cloud experiments, test conditions, and limitations."
lastmod: 2026-12-30T07:00:00+09:00
date: 2026-09-25T09:00:00+09:00
draft: false
layout: "research"
aliases:
  - experiments/
---

**We research, experiment, and share what we learn.**

ROBOCO uses real tasks to explore how far small teams can go with AI. We investigate coding-agent completion, automated model training, tools for specialist domains, and cloud infrastructure, recording the conditions alongside the observations. Results that fall short of expectations also inform our next decisions.

- [Korean performance on local Qwen4](#qwen4-korean)
- [Formal specifications and payment defects](#formal-spec)
- [Five coding agents running on self-hosted Qwen4](#qwen4-agents)
- [Ralph loop completion benchmark](#ralph-loop)
- [Comparing ten languages for the RealWorld backend](#language-benchmark)
- [KSAT AI benchmark](#ksat-benchmark)
- [Serverless autoresearch experiments](#serverless-autoresearch)
- [Topology-based deep learning efficiency experiments](#topology-efficient-dl)
- [Semiconductor EDA experiments](#semiconductor-design)
- [S3 experiments](#s3-experiments)
- [Aurora DSQL comparison](#dsql-experiments)

*Updated December 30, 2026. See the linked reports for the dates and conditions of each experiment.*

---

## Korean performance on local Qwen4 {#qwen4-korean}

**Measured December 29, 2026 · Results published**

Are English benchmark scores enough to choose a model for work in Korean? We gave the same tasks in both languages to Qwen4-35B-A3B, quantized to roughly 3 bits and running on a PC with a 16 GB RTX 5060 Ti.

| Evaluation area | English | Korean |
|---|---:|---:|
| Reading comprehension | 198/200 | 189/200 |
| Subject knowledge | 234/280 | 218/280 |
| Instruction following | 93/100 | 78/100 |
| Checks passed on workplace tasks | 245/245 | 236/245 |

We ran each of eight workplace tasks five times per language. The model passed 96.3% of the checks in Korean. Yet when a notice said no late fee would apply, the model said a fee was due in four of five Korean runs. It answered correctly in all five English runs. Before deploying a model, ask **which decisions would change if it kept making the same mistake**.

For reading, subject knowledge, and instruction following, we ran each item once per language. How we counted words and sentences also affected instruction-following scores. These results may differ for the original model before quantization or for other tasks in Korean.

- [Korean evaluation and examples of incorrect answers (in Korean)](https://roboco.io/qwen4-agent-benchmark/korean/)
- [Item scores and output token counts](https://github.com/roboco-io/qwen4-agent-benchmark/blob/main/data/korean.csv)

---

## Formal specifications and payment defects {#formal-spec}

**Three experiments published · Interim payment concurrency results as of December 27, 2026**

What should we check to tell whether AI implemented a business rule correctly? We ran three experiments, from designing the acceptance criteria to finding errors when requests overlap.

1. **Detecting incorrect rejections** — Checking only approved applications caught one of three deliberately introduced errors. Comparing every outcome with the expected decision caught all three.
2. **Translating prose into decision rules** — Nine models wrote account decision rules in TLA+ and SMT-LIB. Against 6,912 inputs, 16 of 18 first attempts passed at low reasoning effort and 17 of 18 at high effort. With revisions, all 36 passed.
3. **Detecting errors in concurrent payments** — We gave Haiku 5.5 the same code that failed to record a declined payment. We compared reading the code unaided with writing tests or using formal verification tools.

| Three approaches to reviewing payment code | Runs that detected the defect | Median runtime |
|---|---:|---:|
| Reading without tools | 8/11 | 46 s |
| Writing and running tests | 9/10 | 83 s |
| Using Quint | 10/10 | 261 s |

For the unaided review, the detection count includes the initial run and ten repeats. The median runtime uses only the ten repeats.

With Quint, the agent caught the defect every time but took longer. Too few runs were available to rank the tools reliably. For tool-assisted runs, the grader reran the checks to confirm the counterexamples. This comparison cannot tell us the false positive rate on code without the defect.

- [Formal specification benchmark overview (in Korean)](https://roboco.io/formal-spec-benchmark/)
- [Incorrect rejections](https://roboco.io/formal-spec-benchmark/exp001/) · [Generating decision rules](https://roboco.io/formal-spec-benchmark/exp002/) · [Concurrent payments](https://roboco.io/formal-spec-benchmark/exp003/)

---

## Five coding agents running on self-hosted Qwen4 {#qwen4-agents}

**Measured December 24–26, 2026 · 120 runs in the final comparison**

Can agents using the same model differ in how well they finish long tasks? We ran quantized Qwen4-35B-A3B with Basalt on a 96 GB cloud GPU. Each agent ran eight security and development tasks built from synthetic data three times each, then reviewed its work in a fresh conversation after each run.

| Agent | Checks passed | Zero scores in 24 runs |
|---|---:|---:|
| Codex | 403/420 | 0 |
| OpenCode | 392/420 | 1 |
| Pi | 371/420 | 1 |
| Claude Code | 362/420 | 2 |
| Qwen Code | 351/420 | 3 |

All five agents scored full marks on Linux incident analysis and packet analysis. Other tasks separated them. Our initial Codex run omitted the conversation compaction threshold setting and scored 368. We corrected the setting and reran all seven potentially affected tasks. The score rose to 403.

Parallelism varied across agents, and a single zero can materially change the total. The original tasks and grader are private, which limits independent reproduction. Detection rates on real incidents and performance on isolated client networks require separate evaluation.

- [ROBOCO’s self-hosted Qwen4 coding agent benchmark (in Korean)](https://roboco.io/qwen4-agent-benchmark/)
- [Test conditions and records before and after reruns](https://github.com/roboco-io/qwen4-agent-benchmark)

---

## Ralph loop completion benchmark {#ralph-loop}

**Results published · Further experiments ongoing**

**Question:** Can a coding agent take a goal and complete development without human intervention until the result passes verification? How do the model and its execution environment affect that process?

**Method:** Agents implement the same RealWorld backend task. A Ralph loop repeats work and verification, with the official Hurl test suite determining completion. Each experiment records the model, harness, language, and iteration limit; independent re-checks verify the result. A harness is the environment in which the agent uses tools and executes work. This experiment began by measuring an Advisor strategy, in which a stronger model advises and a weaker model executes, and then expanded into a completion comparison across combinations of models and execution environments.

**December 26, 2026 experiment** — We ran Qwen4-35B-A3B with Basalt on a single 16 GB RTX 5060 Ti and gave Pi the task in English. All three main runs passed 13 Hurl scenarios covering 154 HTTP requests on the first iteration. Two independent rechecks also passed. For timing, we excluded one run that shared the inference engine with another task and added a replacement. The three sessions with exclusive access took 3 minutes 6 seconds to 3 minutes 50 seconds.

- [EXP-076 conditions and independent checks (in Korean)](https://github.com/roboco-io/coding-agent-benchmark/blob/main/experiments/076-pi-qwen4-local-basalt/report.md)

**Interpretation:** These results concern a specific task and a limited number of repetitions. Execution dates, tool versions, and billing definitions matter. A single ranking cannot establish superiority across every development task.

- [Completion dashboard](https://roboco.io/coding-agent-benchmark/)
- [Experiment designs, results, and code](https://github.com/roboco-io/coding-agent-benchmark)

---

## Comparing ten languages for the RealWorld backend {#language-benchmark}

**Measured October 18–20, 2026 · 60 main-task runs**

We used Claude Code with Sonnet 5.5 and Opus 5.5 to implement the same backend in each language. We ran three experiments covering TypeScript, Python, Go, Rust and C++ in the first, Java, PHP and C# in the second, and Kotlin and Scala in the third. Each combination ran three times. To pass, both the local server and the container had to handle all 154 Hurl requests successfully.

**All 60 runs passed, but the tradeoffs differed between development and operation.** For example, Kotlin with Spring Boot took less time to implement and cost less at equivalent API rates than Scala with Play. Scala with Play used less idle memory and started faster from a cold start.

We used one framework per language. Differences between these combinations on a single task cannot establish the general superiority of any language.

- [Dashboard of development and runtime metrics by language](https://roboco.io/language-benchmark/)
- [Results and grading criteria by experiment (in Korean)](https://github.com/roboco-io/language-benchmark/blob/main/README.ko.md)

---

## KSAT AI benchmark {#ksat-benchmark}

**2027 exam results published · Three analyses of saved answers and a reasoning effort comparison**

**Question:** How well can the latest AI models solve questions from Korea's College Scholastic Ability Test (KSAT), the national university entrance exam? Do models with similar scores get the same questions wrong? Can a model identify the questions it cannot solve?

**Method:** We render the original odd-numbered-form PDFs of the KSAT as images and present them as they appear, with tools, search, and plugins disabled. Models may abstain on questions they are unsure about, and abstentions are recorded separately from execution errors. For the 2027 exam, we added period 4 (Korean history, social studies, and science) to Korean, mathematics, and English. Each year, we evaluate the new exam right after the test with the same protocol, so that results can be compared across years.

**Observations:** On the 2027 Korean, mathematics, and English exams, several models answered every question correctly, but in period 4, which asks for a great deal of factual knowledge, the number of correct answers differed even among those models. Three studies that analyzed the stored answers without calling the models again observed the following.

- There were cases where several high-scoring models chose the same wrong answer on the same question, and combining the models' answers by vote did not beat the single highest-scoring model of that year. The cases are few, so this does not mean that combining models is useless.
- Taken together, the models that abstained at least once in period 4 of the 2027 exam filtered out more than half of the science questions they failed to answer correctly by abstaining, but in social studies they mostly gave wrong answers without abstaining.
- We found no evidence that the same models score higher on already-public exams than on the new exam. This does not mean there is no training-data contamination, and this data cannot detect small differences.

**Interpretation:** Results right after the test are provisional, graded against the initially released answer key. The further studies are exploratory analyses that observe a single run per model, and they do not establish causes. Publicly released past exams may have been included in model training data. We do not convert raw scores into students' standard scores, percentiles, or grades. Scores and evaluation conditions for each model are available on the dashboard and in the repository, and the figures and limitations of the studies are in each study report.

**Follow-up on reasoning effort** — We reran the 2027 exam at each model’s highest reasoning setting. Of the 15 models, 13 finished every subject. Compared with the baseline, 11 of those 13 scored higher overall and two scored lower. We stopped on December 13 due to cost. We ran each setting once, and some models also used different access routes or question batch sizes. We cannot attribute the score changes solely to reasoning effort.

- [Reasoning effort comparison (in Korean)](https://github.com/roboco-io/KSAT-AI-Benchmark/blob/main/research/reasoning-budget/REPORT-stage2.md)
- [Results dashboard](https://roboco.io/KSAT-AI-Benchmark/)
- [Study reports (in Korean)](https://roboco.io/KSAT-AI-Benchmark/#research)
- [Project repository](https://github.com/roboco-io/KSAT-AI-Benchmark)

---

## Serverless autoresearch experiments {#serverless-autoresearch}

**Results, code, and tutorials published**

**Question:** Can autoresearch experiments that automatically improve models run on cloud GPUs paid for as needed, without keeping a GPU running continuously?

**Method:** We reproduce and extend Karpathy's autoresearch on AWS SageMaker Spot. We explore training settings on L40S and H100 GPUs, repeating candidate generation, parallel training, result collection, and selection. The HUGI pattern uses GPUs only for training; each experiment records its settings and cost.

**Observations:** Published records cover 48 experiments on L40S and H100. They include H100 validation of settings discovered on L40S, costs and validation metrics by GPU, and the effects of startup delays and Spot availability. Reproduction code and an eight-part hands-on tutorial are also available.

**Interpretation:** These results concern specific models, training budgets, and GPU configurations. The H100 comparison with the original project includes single-run results that require repeated validation. Costs and elapsed time depend on region, Spot availability, and startup time.

- [Project repository](https://github.com/roboco-io/serverless-autoresearch)
- [Experiment settings and results](https://github.com/roboco-io/serverless-autoresearch/tree/main/experiments)
- [Hands-on tutorial](https://github.com/roboco-io/serverless-autoresearch/tree/main/docs/vibe-coding-tutorial)

---

## Topology-based deep learning efficiency experiments {#topology-efficient-dl}

**Track A complete (hypothesis rejected) · See the repository for Track B and C status**

**Question:** Can topology and structural mathematics reduce the computational cost of deep learning models (FLOPs, memory, and training time), or improve performance at the same cost?

**Method:** We test this across three tracks. Track A checks whether Persistent Homology summary features can shrink model size for time-series classification. Track B checks whether Simplicial/Cell Complexes can avoid global attention on graphs. Track C checks whether tensor decomposition can compress weights and reduce computation. Each experiment runs with three seeds on SageMaker Managed Spot Training.

**Observations:** In Track A, the small model (PH-MLP) scored 8–32 percentage points lower in F1 than the baseline model (InceptionTime) on all four datasets, missing the success criterion (a drop within 1 percentage point). Analysis attributed this to temporal patterns being lost during feature transformation and to computation costs growing with long time series. The full set of Track A experiments cost about $0.40.

**Interpretation:** These results are limited to the techniques and datasets in Track A. They do not show that topological approaches are ineffective as a whole. Results for Tracks B and C have not been published as of 2026-10-16.

- [Project repository](https://github.com/roboco-io/topology-efficient-deep-learning)
- [Detailed Track A results](https://github.com/roboco-io/topology-efficient-deep-learning/blob/main/results/track_a_results.md)

---

## Semiconductor EDA experiments {#semiconductor-design}

**Exploratory · Selected track results published**

**Question:** Can we learn specialist knowledge with AI while building useful semiconductor design software and models? How can we establish both correctness and practical time savings?

**Method:** In electronic design automation (EDA), we explore an experiment tracker, a timing analyzer, a design-flow failure diagnostic tool, and a power-supply voltage drop (IR drop) prediction model. We define judgment criteria before implementation and verify against reference data and held-out cases not used for training or development. Each track publishes its plan, protocol, results, and learning tutorial.

**Observations:** Published records include an experiment tracker that met correctness criteria but fell short of its time-saving target. The diagnostic tool performed differently on development and held-out cases. These findings point to the need to evaluate correctness, generalization, and practical usefulness separately.

**Scope:** Tracks are at different stages: some have published results, while others remain exploratory or await work. This overview follows the research log and track records; it does not represent a completed commercial EDA system or a manufactured chip.

- [Project repository](https://github.com/roboco-io/semiconductor-design)
- [Track status, results, and tutorials](https://github.com/roboco-io/semiconductor-design/blob/main/tracks/README.md)
- [Research log](https://github.com/roboco-io/semiconductor-design/blob/main/research-log.md)

---

## S3 experiments {#s3-experiments}

**Research · Selected measurements completed**

**Question:** What options emerge when Amazon S3 is used for key-value storage, event archiving, database storage, or file I/O? Under which conditions does each approach fit, and what are its cost and performance constraints?

**Method:** We distinguish literature research from direct measurements. The S3 Files, Mountpoint for S3, and EFS comparison ran read/write workloads with client caches cleared, recording latency, throughput, and unsupported operations. Mounting conditions in a SageMaker training environment were examined separately.

**Observations:** We publish research reports for the individual patterns and measurements comparing file systems. Results depend on workload and caching conditions. The records show why deployment constraints matter alongside performance when choosing an approach.

**Interpretation:** Implementation and measurement are not complete for every pattern. The file-system report records measurements from May 4, 2026, specifying the instance, region, and cache conditions. Its limitations include the possibility that service-side caches remained warm even after client caches were cleared.

- [Project repository](https://github.com/roboco-io/s3-experiments)
- [Research by pattern](https://github.com/roboco-io/s3-experiments/tree/main/docs/research)
- [File-system results and measurement conditions](https://github.com/roboco-io/s3-experiments/blob/main/docs/research/s3-files.md)

---

## Aurora DSQL comparison {#dsql-experiments}

**12 experiments completed · Adoption decision report and usage guide published**

**Question:** For the same workload, how does Aurora DSQL compare with established relational databases in performance, development and operations effort, cost, and constraints?

**Method:** We compared Aurora DSQL with RDS PostgreSQL Multi-AZ instances, Aurora PostgreSQL Provisioned, and Aurora PostgreSQL Serverless v2. Using the same order workload, consistency requirements, and latency objectives, 12 experiments examined SQL compatibility, contention and consistency, OLTP throughput and latency, connections, failure and recovery, bursts and idle periods, operations work, large queries, and cost. We publish conditions, measurements, and execution code.

**Observations:** With 256 fixed connections, DSQL handled more than 24,541 requests per second within the latency objectives; the best results within the objectives for the comparison services were 11,559 for Aurora Serverless v2, 5,839 for RDS Multi-AZ, and 3,375 for Aurora Provisioned. In exchange, each query took 3–6 times longer than on Aurora (write p95 about 30–40 ms), 16 of 35 existing SQL checks needed changes, and conflict retries and split transactions (3,000 rows, 300 seconds) were mandatory. Cost scaled with requests at about USD 0.31 per million, so DSQL was cheaper than fixed instances when average load stayed below about 1,100 requests per second or when services sat idle for long periods. Point-in-time restore was not available.

**Interpretation:** The experiments ran from September 24 to 29, 2026, in the Seoul Region with one order workload and about 5 GiB of data. Most measurements ran once, and 9 of the 12 experiments covered only part of the plan (MVP). The DSQL throughput is a lower bound close to the load generator's limit, and DSQL and the comparison services were measured on different days with different load generator types.

- [DSQL adoption decision report](https://roboco.io/dsql-experiments/decision/)
- [Aurora DSQL usage guide for people and coding agents](https://roboco.io/dsql-experiments/guide/)
- [Public experiment notes](https://roboco.io/dsql-experiments/)
- [Experiment plan and code](https://github.com/roboco-io/dsql-experiments)

---

## From experiments to your production system

These experiments provide evidence for choosing tools and infrastructure and designing verification criteria and operating conditions. In your environment, we assess fit through real work in a [software factory pilot and setup](/en/solutions/).

[Discuss a pilot using your own work](/en/contact/) · [Explore ROBOCO's tools and methods](/en/products/)
