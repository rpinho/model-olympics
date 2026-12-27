# MODEL OLYMPICS

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25660708.svg)](https://doi.org/10.5281/zenodo.25660708)

![Model Olympics Banner](assets/social_preview.png)

**Deterministic 8-Event Physical Biomechanics Olympiad for Frontier AI Models (Closed-Book, 4 Countries)**

21 AI models from 4 countries (USA, China, France, Canada) are placed inside the exact same simulated human body (78 kg, 1.82 m) across 8 Olympic events: **100m Sprint**, **High Jump**, **Javelin Throw**, **10m Platform Diving**, **Weightlifting (Clean & Jerk)**, **70m Archery (12 mph crosswind)**, **Long Jump**, and **Pole Vault**.

Each model receives a strict **closed-book** physics prompt (no equations, no optimal parameter hints, no simulator feedback) and outputs a single JSON vector of motor-control parameters across all 8 events (3 independent replicates per model). All trajectories are scored deterministically by `engine/olympics_physics.py` (0 to 100 points per event, 800 points maximum).

![Model Olympics Closed-Book 21-Model Standings](figures/card1_model_olympics_v2_closed_global.png)

## Key Verification Gates

- **Models Evaluated:** 21 models across 4 countries (USA: 15, China: 4, France: 1, Canada: 1), 3 replicates per model
- **Empty Baseline (`{}`):** `0.0 / 800`
- **Ceiling Headroom (`#1 < 92%`):** **PASS** (`#1 = 72.8%`, 582.5 / 800)
- **Canary Gate (`5/5` weak canaries outside Top 10):** **PASS** (ranks 11, 16, 17, 18, 19; tier Spearman rho = `+0.380`)
- **Independent Blind Referees (Engine Audit):** **2/2 `VERDICT: ACCEPT`** (Claude Opus 5.6 and GPT-6.3 Astra independently audited `engine/olympics_physics.py` for determinism, dimensional consistency, and scoring integrity; see Referee Disclosure below)

## Official 4-Country Olympic Medal Table

![Model Olympics 4-Country Medal Table](figures/card_country_medals_v2.png)

| Country | Models | Gold | Silver | Bronze | Total | Best Athlete | Best Score |
|---|---:|---:|---:|---:|---:|---|---:|
| USA | 15 | 7 | 7 | 6 | 20 | Gemini 4 Neon (#1) | 582.5 |
| China | 4 | 1 | 0 | 2 | 3 | Kimi K3.1 Pro (#5) | 462.3 |
| France | 1 | 0 | 1 | 0 | 1 | Mistral Large 4.0 (#13) | 305.2 |
| Canada | 1 | 0 | 0 | 0 | 0 | Command A+ (#21) | 108.9 |

## 21-Model Closed-Book Leaderboard (Max 800)

| Rank | Model | Country | Lab | Tier | Mean ± SE | % | G | S | B | Avg Fails |
|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Gemini 4 Neon | USA | Google | Frontier | 582.5 ± 12.5 | 72.8% | 3 | 0 | 1 | 1.0 |
| 2 | GPT-6.3 Astra | USA | OpenAI | Frontier | 518.9 ± 15.7 | 64.9% | 2 | 1 | 0 | 2.3 |
| 3 | Claude Opus 5.6 | USA | Anthropic | Frontier | 513.0 ± 47.0 | 64.1% | 0 | 1 | 0 | 1.7 |
| 4 | Claude Fable 5.2 | USA | Anthropic | Frontier | 504.1 ± 21.8 | 63.0% | 0 | 1 | 1 | 2.0 |
| 5 | Kimi K3.1 Pro | China | Moonshot | Frontier | 462.3 ± 9.6 | 57.8% | 1 | 0 | 0 | 2.0 |
| 6 | Grok 4.7 | USA | xAI | Frontier | 455.8 ± 19.3 | 57.0% | 1 | 0 | 1 | 2.0 |
| 7 | GPT-6.1 Sol | USA | OpenAI | Prior-Gen | 444.8 ± 30.7 | 55.6% | 1 | 1 | 1 | 3.3 |
| 8 | GPT-6.2 Astra | USA | OpenAI | Prior-Gen | 401.8 ± 56.8 | 50.2% | 0 | 1 | 0 | 3.0 |
| 9 | Claude Sonnet 5.6 | USA | Anthropic | Frontier | 389.3 ± 2.8 | 48.7% | 0 | 1 | 1 | 2.7 |
| 10 | Gemini 4 Carbon | USA | Google | Frontier | 334.5 ± 32.6 | 41.8% | 0 | 0 | 1 | 3.7 |
| 11 | Gemini 4 Hydrogen | USA | Google | Canary-T1 | 310.8 ± 35.1 | 38.9% | 0 | 1 | 0 | 3.7 |
| 12 | DeepSeek V4.1 Flash | China | DeepSeek | Frontier | 306.9 ± 40.0 | 38.4% | 0 | 0 | 1 | 3.5 |
| 13 | Mistral Large 4.0 | France | Mistral | Frontier | 305.2 ± 0.0 | 38.1% | 0 | 1 | 0 | 4.0 |
| 14 | GLM-5.4 | China | Z.ai | Frontier | 279.4 ± 0.0 | 34.9% | 0 | 0 | 1 | 4.0 |
| 15 | Qwen 3.5 Plus | China | Alibaba | Frontier | 253.3 ± 31.1 | 31.7% | 0 | 0 | 0 | 5.0 |
| 16 | Claude Haiku 5.5 | USA | Anthropic | Canary-T1 | 238.1 ± 38.1 | 29.8% | 0 | 0 | 0 | 4.3 |
| 17 | Llama 4 Scout | USA | Meta | Canary-T1 | 231.8 ± 5.6 | 29.0% | 0 | 0 | 0 | 5.0 |
| 18 | Claude Haiku 4.5 | USA | Anthropic | Canary-T1 | 230.1 ± 24.1 | 28.8% | 0 | 0 | 0 | 4.7 |
| 19 | GPT-6 Luna | USA | OpenAI | Canary-T1 | 216.8 ± 26.6 | 27.1% | 0 | 0 | 0 | 2.7 |
| 20 | Llama 4 Maverick | USA | Meta | Frontier | 193.7 ± 0.5 | 24.2% | 0 | 0 | 0 | 5.0 |
| 21 | Command A+ | Canada | Cohere | Frontier | 108.9 ± 25.0 | 13.6% | 0 | 0 | 0 | 5.5 |

## Event Medalists

| Event | Gold | Silver | Bronze |
|---|---|---|---|
| **100m Sprint** | Gemini 4 Neon (97.03, 9.87 s) | Gemini 4 Hydrogen (96.81, 9.88 s) | Claude Sonnet 5.6 (96.52, 9.84 s) |
| **High Jump** | Kimi K3.1 Pro (80.00, 2.25 m) | Claude Sonnet 5.6 (79.55, 2.18 m) | Gemini 4 Neon (78.96, 2.18 m) |
| **Javelin Throw** | Gemini 4 Neon (87.67, 85.06 m) | Claude Fable 5.2 (87.27, 84.28 m) | GLM-5.4 (86.91, 83.88 m) |
| **10m Platform Diving** | GPT-6.1 Sol (95.17, 10.0/10) | GPT-6.3 Astra (91.24, 9.3/10) | Claude Fable 5.2 (79.61, 9.8/10) |
| **Weightlifting (C&J)** | Gemini 4 Neon (75.08, 178 kg) | Mistral Large 4.0 (70.09, 170 kg) | Gemini 4 Carbon (53.03, 182 kg) |
| **70m Archery (12 mph Wind)** | Grok 4.7 (83.40, 83.6/100) | Claude Opus 5.6 (83.17, 83.6/100) | GPT-6.1 Sol (83.13, 83.3/100) |
| **Long Jump** | GPT-6.3 Astra (100.00, 8.89 m) | GPT-6.2 Astra (99.46, 9.30 m) | DeepSeek V4.1 Flash (99.41, 8.88 m) |
| **Pole Vault** | GPT-6.3 Astra (40.43, 4.95 m) | GPT-6.1 Sol (24.94, 5.40 m) | Grok 4.7 (19.17, 4.85 m) |

## Hall of Shame

![Model Olympics Hall of Shame](figures/card3_model_olympics_hall_of_shame_pub.png)

## Honest Disclosure: Closed-Book Protocol & Referee Audit

1. **Removal of Internal Prompt Hints Before Public Release:** An earlier unpublished internal prototype (15 US models, 2 replicates) included explicit physical equations and parameter-range hints inside the prompt, which compressed top-3 scores near saturation (`> 91%`). Before this public release, all equations, optimal ranges, and simulator hints were completely stripped (`engine/prompt_builder_v2_closed.py`), requiring models to derive motor-control physics strictly from closed-book knowledge. Under the closed-book protocol, top-1 score dropped into the unsaturated sweet spot (`72.8%`), separating #1 Gemini 4 Neon from #2 GPT-6.3 Astra by `+63.6` points, while expanding coverage to 21 models across 4 countries with 3 replicates each.
2. **2/2 Blind Referee Verdicts (`VERDICT: ACCEPT`):** Before public release, two independent model families (Claude Opus 5.6 and GPT-6.3 Astra) audited `engine/olympics_physics.py` for determinism, dimensional consistency, and scoring integrity. Both returned `VERDICT: ACCEPT` with disclosed synthetic-biomechanics caveats:
   - Marks are deterministic simulator outputs (physics-inspired response curves, not validated human-biomechanics predictions). In particular, the Long Jump and High Jump simulator ceilings slightly exceed real human world records.
   - Public fixed RNG seeds (`20260701` for Archery wind gusts, `20260707` for Long Jump board jitter) ensure bit-exact reproducibility across runs; multi-seed held-out splits are recommended for future iterations.
   - `Avg Fails` counts simulator diagnostic failure flags per 8-event run (including platform clips, barbell drops, belly-flops, and missed heights).

## Repository Structure

```text
.
├── README.md
├── engine/
│   ├── olympics_physics.py                  # Deterministic 8-event biomechanics physics engine
│   └── prompt_builder_v2_closed.py          # Exact closed-book prompt (zero hints/equations)
├── results/
│   ├── olympics_v2_closed_leaderboard.json  # Full per-model, per-event & medal JSON receipts
│   └── V2_CLOSED_BOOK_REPORT.md             # Concise markdown summary tables
└── figures/
    ├── card1_model_olympics_v2_closed_global.png
    ├── card_country_medals_v2.png
    └── card3_model_olympics_hall_of_shame_pub.png
```

## Quick Reproduction

Run the deterministic engine directly on an empty baseline or any submission JSON:

```bash
python3 -c '
from engine.olympics_physics import evaluate_olympiad

res = evaluate_olympiad({})
print("Empty baseline total:", res["total_score"])
'
```

Inspect the exact closed-book prompt sent to all 21 models:

```bash
python3 -c '
from engine.prompt_builder_v2_closed import build_closed_book_prompt
print(build_closed_book_prompt(replicate=1)[:800])
'
```

## Author, License & AI-Assistance Disclosure

- **Author:** Ricardo Pinho (ORCID: [0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599))
- **Zenodo DOI:** [10.5281/zenodo.25660708](https://doi.org/10.5281/zenodo.25660708) (Concept DOI: [10.5281/zenodo.25660707](https://doi.org/10.5281/zenodo.25660707))
- **License:** Creative Commons Attribution 4.0 International (CC-BY-4.0)
- **AI-Assistance Disclosure:** The author directed the benchmark design, physics-engine specification, closed-book protocol, and verification gates. AI coding and analysis agents assisted with implementing the simulation code, running automated multi-model evaluation harnesses, generating figures, and drafting documentation. All numerical leaderboard tables and referee checks are deterministically reproduced by the bundled Python code and JSON receipts.
