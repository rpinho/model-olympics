# MODEL OLYMPICS v2.0 (CLOSED-BOOK) — 4-Country Global Leaderboard

- Models Evaluated: **21** across **4 Countries** (USA, China, France, Canada; 3 replicates each)
- Ceiling Headroom (`#1 < 92%`): **PASS** (`#1 = 72.8%`)
- Canary Gate (`5/5` weak canaries outside Top 10): **PASS** (Spearman rho = `+0.380`)

## Official 4-Country Olympic Medal Table

| Country | Models | Gold | Silver | Bronze | Total | Best Athlete | Best Score |
|---|---:|---:|---:|---:|---:|---|---:|
| USA | 15 | 7 | 7 | 6 | 20 | Gemini 4 Neon (#1) | 582.5 |
| China | 4 | 1 | 0 | 2 | 3 | Kimi K3.1 Pro (#5) | 462.3 |
| France | 1 | 0 | 1 | 0 | 1 | Mistral Large 4.0 (#13) | 305.2 |
| Canada | 1 | 0 | 0 | 0 | 0 | Command A+ (#21) | 108.9 |

## Individual Closed-Book Leaderboard (Max 800)

| Rank | Model | Country | Lab | Tier | Mean ± SE | % | G | S | B | Fails |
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
