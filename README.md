# Financial Decision Assistant

A production-grade, AI-powered financial decision support system built with **FastAPI**, **React**, and a real **RAG (Retrieval-Augmented Generation)** pipeline. It helps users evaluate loans, EMIs, and spending decisions with clear analysis, visual breakdowns, and actionable recommendations.

This is not a chatbot. It is a decision-support system that extracts structured data from your queries, runs real financial calculations, retrieves relevant rules from a knowledge base, and gives you a clear verdict.

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    FRONTEND (React)                  │
│  Query Form / User Profile / Results Dashboard       │
│  Charts (Recharts) / What-If / Alternatives          │
└────────────────────────┬────────────────────────────┘
                         │ HTTP (JSON)
                         ▼
┌─────────────────────────────────────────────────────┐
│                  BACKEND (FastAPI)                    │
│  /api/query    /api/analyze    /api/what-if           │
│  /api/health                                         │
│                                                      │
│  ┌──────────────────────────────────────────────┐    │
│  │             Decision Engine                   │    │
│  │  ┌────────────┐  ┌───────────────────────┐   │    │
│  │  │Query Parser│  │Financial Calculator    │   │    │
│  │  │(NLP/Regex) │  │(EMI, Interest, etc.)  │   │    │
│  │  └────────────┘  └───────────────────────┘   │    │
│  │  ┌─────────────────────────────────────────┐ │    │
│  │  │   RAG Pipeline                          │ │    │
│  │  │  sentence-transformers -> FAISS index   │ │    │
│  │  │  60-entry financial knowledge base      │ │    │
│  │  └─────────────────────────────────────────┘ │    │
│  │  ┌────────────┐  ┌──────────────────────────┐│    │
│  │  │LLM Service │  │  Cache (LRU + TTL)      ││    │
│  │  │(OpenAI opt)│  │                          ││    │
│  │  └────────────┘  └──────────────────────────┘│    │
│  └──────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────┘
```

---

## Project Structure

```
financial-advisor/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app, lifespan, CORS
│   │   ├── config.py            # Configuration from env vars
│   │   ├── models/
│   │   │   └── schemas.py       # Pydantic request/response models
│   │   ├── services/
│   │   │   ├── financial_calculator.py  # EMI, amortization, affordability
│   │   │   ├── query_parser.py          # NLP extraction from free text
│   │   │   ├── rag_pipeline.py          # FAISS + sentence-transformers RAG
│   │   │   ├── llm_service.py           # OpenAI or rule-based generation
│   │   │   └── decision_engine.py       # Orchestrator with multi-factor scoring
│   │   ├── api/
│   │   │   └── routes.py        # API endpoint definitions
│   │   └── utils/
│   │       ├── cache.py         # LRU cache with TTL
│   │       └── logger.py        # Logging configuration
│   ├── requirements.txt
│   ├── run.py                   # Server entry point
│   └── .env.example             # Environment variable template
├── frontend/
│   ├── package.json
│   ├── vite.config.js           # Vite config with API proxy
│   ├── index.html
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── index.css            # Full design system
│       ├── api/
│       │   └── client.js        # Backend API functions
│       └── components/
│           ├── Header.jsx
│           ├── UserProfile.jsx
│           ├── QueryForm.jsx
│           ├── DemoScenarios.jsx
│           ├── LoadingSpinner.jsx
│           ├── ResultsDashboard.jsx
│           ├── EMIBreakdownChart.jsx
│           └── YearlyBreakdownChart.jsx
├── data/
│   └── knowledge_base.json     # 60 financial scenarios & rules
└── README.md
```

---

## Setup Instructions

### Prerequisites

- **Python 3.9+**
- **Node.js 18+** and **npm**
- About 500MB free disk space (for the sentence-transformer model on first run)

### Step 1: Backend Setup

```bash
cd financial-advisor/backend

# Create a virtual environment
python3 -m venv venv
source venv/bin/activate    # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment config (optional, works without it)
cp .env.example .env

# Start the backend server
python run.py
```

The backend starts at **http://localhost:8000**.
On first run, the sentence-transformers model (~80MB) will download automatically.

### Step 2: Frontend Setup

Open a new terminal:

```bash
cd financial-advisor/frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

The frontend starts at **http://localhost:5173**.
The Vite dev server proxies `/api/*` requests to the backend automatically.

### Step 3: Open the App

Go to **http://localhost:5173** in your browser.

### Optional: OpenAI Integration

To use GPT for richer natural language explanations, add your API key to `backend/.env`:

```
OPENAI_API_KEY=sk-your-key-here
```

The system works perfectly without it using built-in rule-based reasoning.

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/query` | POST | Process a natural language financial query |
| `/api/analyze` | POST | Analyze structured loan parameters |
| `/api/what-if` | POST | Run what-if analysis with custom variations |
| `/api/health` | GET | Check system health and RAG readiness |

### Example: POST /api/query

```json
{
  "query": "Should I take a 15 lakh home loan at 8.5% for 10 years?",
  "user_profile": {
    "monthly_income": 65000,
    "risk_appetite": "moderate",
    "existing_emis": 0
  }
}
```

---

## Demo Queries and Expected Outputs

### Query 1: Home Loan Assessment

> "Should I take a 15 lakh home loan at 8.5% for 10 years? My income is 65000/month."

**Expected Results:**
- **EMI:** ~₹18,579/month
- **Total Interest:** ~₹7.29 lakhs
- **Total Payment:** ~₹22.29 lakhs
- **EMI/Income:** ~28.6%
- **Decision:** Good
- **Reasoning:** The EMI is within comfortable range at under 30% of income. Total interest is about 49% of the loan amount, which is reasonable for a 10-year tenure.

### Query 2: Personal Loan Warning

> "Is a 5 lakh personal loan at 14% for 3 years a good idea? I earn 40K per month."

**Expected Results:**
- **EMI:** ~₹17,087/month
- **Total Interest:** ~₹1.15 lakhs
- **EMI/Income:** ~42.7%
- **Decision:** Risky
- **Reasoning:** The EMI consumes over 40% of income, leaving limited room for other expenses. At 14%, the interest rate is average for personal loans but the affordability is stretched.

### Query 3: Car Loan Analysis

> "I want a car loan of 4 lakhs at 9% for 5 years. My salary is 45000."

**Expected Results:**
- **EMI:** ~₹8,303/month
- **Total Interest:** ~₹0.98 lakhs
- **EMI/Income:** ~18.5%
- **Decision:** Good
- **Reasoning:** EMI is under 20% of income, manageable for a necessary asset. Total interest is reasonable at 24.5% of the loan amount.

---

## Features

### Core Features
- Natural language query understanding with regex-based NLP
- Real EMI calculations using standard financial formulas
- Full RAG pipeline: sentence-transformers + FAISS vector search
- Multi-factor decision scoring (affordability, rate, tenure, interest burden)
- 60-entry financial knowledge base covering loans, savings, debt, and investments
- Color-coded risk assessment (Good / Moderate / Risky / Avoid)
- Year-by-year amortization breakdown with interactive charts

### Advanced Features
- **Query caching** with LRU eviction and TTL expiration
- **User profiles** (income, risk appetite, existing EMIs, age)
- **What-if analysis** comparing different rates and tenures
- **Alternative suggestions** (shorter tenure, lower rate, larger down payment)
- **"Why this recommendation?"** section with detailed factor analysis
- **Dual input mode**: free text or structured form
- **OpenAI integration** (optional, falls back gracefully)

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, FastAPI, Pydantic |
| RAG | sentence-transformers (all-MiniLM-L6-v2), FAISS |
| LLM | OpenAI API (optional), rule-based fallback |
| Frontend | React 18, Vite, Recharts |
| Styling | Vanilla CSS with custom design system |
| Caching | In-memory LRU with TTL |

---

## Financial Logic

### EMI Formula
```
EMI = P * r * (1+r)^n / ((1+r)^n - 1)
where:
  P = Principal loan amount
  r = Monthly interest rate (annual_rate / 12 / 100)
  n = Total number of months (years * 12)
```

### Decision Thresholds (EMI/Income Ratio)
| Ratio | Decision |
|-------|----------|
| Under 30% | Good |
| 30% to 40% | Moderate |
| 40% to 50% | Risky |
| Above 50% | Avoid |

Additional factors: interest rate vs market benchmarks, total interest burden, tenure length, existing loan obligations, and user risk appetite.

---

## License

MIT
