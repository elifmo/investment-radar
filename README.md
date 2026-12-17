# Investment Radar

Daily stock scan and decision-support dashboard for the **US** market.

The pipeline scores a large universe, writes results to Firestore, and the dashboard reads them. You decide. The system does not place trades and is **not financial advice**.

Live dashboard: [investment-radar-usa.web.app](https://investment-radar-usa.web.app)

---

## What it does

On a weekday schedule (GitHub Actions), `src/pipeline.py`:

1. Pulls prices (Yahoo Finance)
2. Filters for events (volume, EMA, RSI, support, 52-week high)
3. Scores technicals (0–100)
4. Enriches USA names (relative strength, sector, macro, quality, earnings)
5. Writes a short **Momentum** list, an **Oversold / Fib bounce** radar, a **sector heatmap**, and an **ETF scan**

The USA site currently shows:

- **Momentum** — ranked setups with score, streak, and ticker detail (support / resistance, decision)
<img width="2866" height="1464" alt="image" src="https://github.com/user-attachments/assets/e4477bcd-a0fa-4d30-ba4f-3cb6e9b9a228" />



- **Oversold** — Fib pullback + 4h EMA5/20 cross, daily confirm, 5-day window
<img width="2868" height="1222" alt="image" src="https://github.com/user-attachments/assets/c1110498-040d-4bea-9562-d3731e4ef488" />


- **Sector heatmap** — S&P 500 map + GICS / regime context
<img width="2876" height="1294" alt="image" src="https://github.com/user-attachments/assets/207ca997-7b7d-4935-8c48-006813bcc9f7" />


- **ETF scan** — EUR-listed ETFs with levels in the ticker panel
<img width="2356" height="730" alt="image" src="https://github.com/user-attachments/assets/e5fa6032-a8de-47b0-9f9a-be0c16290c1c" />


- **Deep Dive** — per-ticker AI brief (Cloud Function)
<img width="1332" height="1452" alt="image" src="https://github.com/user-attachments/assets/d9bc5a30-bd48-467d-b964-889411960480" />


- Auth is only required for private **My Radar** data (watchlist / thesis). Scan results are public reads.

---

## How I built it

I'm a product manager, not a software engineer. I built Investment Radar so I would no longer have to scan hundreds of stocks by hand, and to learn how far AI coding agents can take a real product.

- **My role:** I made the product decisions: which problem to solve, which signals matter, what the dashboard shows and what it must never do. One core rule: the system never tells me to buy or sell. It shows setups with their reasoning and the risk, and I decide.
- **Code for rules, AI for judgment:** Anything deterministic stays in code: technical scores, filters, position sizing, entry timing and portfolio fit. The LLM only does the work that needs judgment or language. An orchestrator agent ranks actions and resolves conflicts between signals, other agents write the macro, sector, earnings and risk summaries, and Deep Dive writes a brief per stock. This keeps the results repeatable and the API cost under control.
- **Working with AI:** I wrote the specs and plans in Markdown (see `docs/CLAUDE_EN.md` and `beta-version/`) and built the code with Claude Code and Cursor. I reviewed what they produced, ran it and iterated.
- **Product process:** Before building a feature, I made clickable HTML mock-ups and scenario maps (in `beta-version/`) to test the flow, then turned them into a development plan.

---

## Architecture

```
GitHub Actions (weekdays)
        │
        ▼
src/pipeline.py  →  Firestore
        │
        ▼
Firebase Hosting  (frontend/usa)
```

There is no app server. The dashboard talks to Firestore (and Deep Dive to a Cloud Function).

**Universe (config-driven):**

| Source | Typical size | File |
|--------|----------------|------|
| S&P 500 | ~503 | `config/sp500.yaml` |
| Nasdaq-100 extras | ~15 | `config/nasdaq100.yaml` |
| Extra watch names | ~7 | `config/universe.yaml` |
| **USA scan (default `sp500_nasdaq`)** | **~525** | `src/usa_universe.py` |

Refresh the index lists with `scripts/refresh_sp500_universe.py` and `scripts/refresh_nasdaq100_universe.py`; each run also saves a dated copy in `config/universe_history/` (never overwritten). Check the result with `scripts/validate_usa_universe.py --market-data`.

Thresholds live in `config/factors.yaml` (`min_score`, weights, oversold, Fib radar).

---

## Repository layout

```
config/                 scores, universes, ETFs, themes
src/                    pipeline, TA, layers, Firestore writers
src/layers/             RS, sector, macro, quality, oversold, Fib radar
frontend/usa/           USA dashboard (single HTML/JS app)
functions/              Deep Dive Cloud Function
backtest/               historical tests and reports
docs/                   extra notes (auth, roadmap)
.github/workflows/      scheduled pipeline
```

---

## Local setup

**Needs:** Python 3.11+, Firebase CLI, a Firebase project.

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

1. Firebase Console → Project settings → Service accounts → generate a private key  
2. Save it as `serviceAccountKey.json` in the repo root (**gitignored — never commit**)  
3. Optional: copy `.env.example` to `.env` for local extras

```bash
cd src
python pipeline.py usa           # USA 4h scan
python pipeline.py usa --daily   # + heatmap + ETF
```

Deploy the dashboard:

```bash
firebase deploy --only hosting:investment-radar-usa
firebase deploy --only firestore:rules
```

Full commands, cron times, and troubleshooting: **[docs/QUICK_START_DEPLOYMENT_EN.md](docs/QUICK_START_DEPLOYMENT_EN.md)**  
Architecture: **[docs/CLAUDE_EN.md](docs/CLAUDE_EN.md)**  
Everything else: **[docs/README.md](docs/README.md)**

---

## Security before you fork or open the repo

Do **not** commit:

- `serviceAccountKey.json`, `.env`, `.env.save`
- Anthropic / Alpha Vantage / other API keys
- personal `config/portfolio.yaml` trade history

Firebase **web** API keys in `frontend/*/index.html` are normal for client apps; lock them down with Firebase Auth, App Check, and hosting domains. Rotate any Admin private key that ever left your machine.

---

## Disclaimer

This is a personal research tool. Signals can be late, incomplete, or wrong. Nothing here is a recommendation to buy or sell any security.
