# 🕵️ DealHunter — Your Autonomous AI Shopping Intelligence Agent

\<p align="center">   \<b>Don't just search for products. Let AI hunt for the best deal.\</b> \</p>

\<p align="center">   An Agentic AI-powered shopping intelligence platform that researches products, compares specifications, analyzes review evidence, evaluates seller reliability, and helps users make smarter purchasing decisions. \</p>

\<p align="center">
&#x20; \<img src="[https://img.shields.io/badge/Project-Agentic%20AI-8A2BE2?style=for-the-badge](https://img.shields.io/badge/Project-Agentic%20AI-8A2BE2?style=for-the-badge)" />
&#x20; \<img src="[https://img.shields.io/badge/Status-In%20Development-orange?style=for-the-badge](https://img.shields.io/badge/Status-In%20Development-orange?style=for-the-badge)" />
&#x20; \<img src="[https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge\&logo=python\&logoColor=white)" />
&#x20; \<img src="[https://img.shields.io/badge/License-TBD-lightgrey?style=for-the-badge](https://img.shields.io/badge/License-TBD-lightgrey?style=for-the-badge)" />
\</p>

---

## ⚡ What is DealHunter?

Online shopping often means opening multiple websites, comparing dozens of products, checking reviews, tracking prices, and trying to figure out which option is actually worth buying.

**DealHunter aims to automate that entire decision-making process.**

Instead of simply returning a list of products, DealHunter uses a coordinated AI workflow to understand what you need, research available options, compare evidence, and explain which products best match your requirements.

### 🎯 Example

You ask:

> Find me a laptop under ₹75,000 for AI/ML development, coding, and gaming. I need at least 16GB RAM, a dedicated GPU, good battery life, and upgradeable memory.

DealHunter aims to:

1. 🧠 Understand your requirements and constraints.
2. 🔍 Research products from supported sources.
3. ⚖️ Compare specifications and available listings.
4. ⭐ Analyze available review evidence.
5. 🛡️ Evaluate seller and source reliability.
6. 🏆 Rank suitable products using transparent scoring.
7. 📊 Explain the advantages and disadvantages of each recommendation.
8. 🔔 Help track prices and target-price alerts.

**The goal: Less searching. Better decisions. Smarter shopping.**

---

## 🧠 Why Agentic AI?

A traditional shopping application mainly retrieves and displays products.

DealHunter is designed around a more intelligent workflow:

**Understand → Plan → Research → Compare → Verify → Decide**

It uses specialized AI workflow components that cooperate to complete a user's shopping objective.

### 🤖 Multi-Agent Architecture

| Agent / Component             | Responsibility                                                         |
| ----------------------------- | ---------------------------------------------------------------------- |
| 🧠 Planner Agent              | Understands user intent and extracts shopping requirements.            |
| 🔎 Product Research Agent     | Searches supported providers and collects product listings.            |
| ⚖️ Comparison Agent           | Compares specifications, prices, and product features.                 |
| ⭐ Review Intelligence Agent   | Analyzes available review evidence and sentiment.                      |
| 🛡️ Trust & Reliability Agent | Evaluates seller/source evidence and data freshness.                   |
| 👤 User Preference Agent      | Uses explicit user preferences to personalize recommendations.         |
| 🏆 Decision Agent             | Applies constraints and transparent scoring to rank suitable products. |

### 🔄 How the workflow operates

```mermaid
flowchart TD
    A["User Shopping Request"] --> B["Planner Agent"]
    B --> C["Product Research Agent"]
    C --> D["Product Comparison Agent"]
    D --> E["Review Intelligence Agent"]
    E --> F["Trust & Reliability Agent"]
    F --> G["Decision & Verification"]
    G --> H["Ranked Recommendations"]
    H --> I["Price Tracking & Alerts"]
```

The workflow is coordinated using **LangGraph**, allowing components to share state, follow conditional paths, and handle failures.

---

## 🛠️ Technology Stack

| Layer               | Technologies            |
| ------------------- | ----------------------- |
| Frontend            | React, TypeScript, Vite |
| UI                  | Tailwind CSS, shadcn/ui |
| Backend             | Python, FastAPI         |
| AI Models           | Ollama, Qwen            |
| Agent Orchestration | LangGraph               |
| AI Integrations     | LangChain (optional)    |
| Database            | PostgreSQL              |
| ORM & Migrations    | SQLAlchemy, Alembic     |
| Background Jobs     | APScheduler             |
| Testing             | Pytest, HTTPX, Vitest   |

---

## ✨ Planned Features

- [x] Project architecture and security planning
- [x] Natural-language shopping requirement extraction
- [x] Multi-agent shopping research workflow
- [x] Product search through supported providers
- [x] Product comparison and specification matching
- [x] Evidence-based review intelligence
- [x] Seller/source reliability assessment
- [x] Transparent product recommendation scoring
- [x] Personalized shopping preferences
- [x] Product watchlist
- [x] Price history and target-price alerts
- [x] Interactive shopping dashboard
- [x] Authentication and user-specific data isolation
- [ ] Automated tests and deployment

*Feature checkboxes represent project progress and will be updated as implementation is completed.*

---

## 🏆 Intelligent Product Ranking

DealHunter is designed to use a transparent scoring system rather than relying entirely on an LLM's opinion.

Proposed scoring weights:

| Evaluation Factor           | Weight |
| --------------------------- | -----: |
| Specification Match         |    35% |
| Value for Money             |    25% |
| User Preference Match       |    15% |
| Review Evidence             |    15% |
| Seller / Source Reliability |    10% |

Hard requirements, such as maximum budget or minimum RAM, are checked separately.

Missing information is treated as uncertainty rather than automatically receiving a perfect score.

**Important design principle:** Deterministic Python logic handles calculations and ranking. LLMs help interpret requirements and explain results.

---

## 🔐 Security & Reliability

DealHunter is being designed with security and trustworthy recommendations in mind.

- Secure authentication and password hashing.
- User-specific data isolation.
- Environment-based secret management.
- Input validation and API protection.
- Source attribution and timestamps for product data.
- Explicit separation of demo data and live provider data.
- No fabricated product prices, ratings, or reviews.
- No bypassing CAPTCHA, login restrictions, or anti-bot protections.

---

## 🏗️ Project Architecture

```text
DealHunter/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── agents/
│   │   ├── workflows/
│   │   ├── services/
│   │   ├── providers/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── core/
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── services/
│   │   └── App.tsx
│   └── package.json
│
├── docs/
│   ├── architecture/
│   └── security/
│
├── .gitignore
├── .env.example
└── README.md
```

*The structure above represents the intended architecture and may evolve during development.*

---

## 🚀 Getting Started

### Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL
- Git
- Ollama

### 1. Clone the repository

```bash
git clone https://github.com/Jeevan-33/DealHunter.git
cd DealHunter
```

### 2. Set up the Python environment

```bash
cd backend

python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Set up Ollama

Install Ollama from:

[https://ollama.com/](https://ollama.com/)

Download a supported model:

```bash
ollama pull qwen2.5:7b
```

Start the Ollama service:

```bash
ollama serve
```

Model selection depends on available system resources.

### 4. Configure environment variables

Create your local `.env` file using `.env.example` as a reference.

Never publish credentials or API keys.

### 5. Run the backend

```bash
uvicorn app.main:app --reload
```

Backend API:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

### 6. Run the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend:

```text
http://localhost:5173
```

*Setup commands and paths will be finalized as the implementation evolves.*

---

## 🧪 Testing

Backend tests:

```bash
pytest
```

Frontend tests:

```bash
npm test
```

The project aims to test agent workflows, product filtering, scoring logic, API endpoints, authentication, and user-data isolation.

---

## 🗺️ Development Roadmap

| Phase | Milestone                           |
| ----- | ----------------------------------- |
| 00    | Architecture & Security Design      |
| 01    | Project Foundation & Environment    |
| 02    | Database & Authentication           |
| 03    | Product Data & Provider Adapters    |
| 04    | AI Requirement Planner              |
| 05    | LangGraph Agent Workflow            |
| 06    | Comparison, Verification & Ranking  |
| 07    | Frontend Dashboard                  |
| 08    | Watchlists & Price Tracking         |
| 09    | Testing, Deployment & Documentation |

---

## 💡 Engineering Principles

- **Agentic, not just conversational:** The system should perform useful multi-step work.
- **Evidence over assumptions:** Recommendations should be supported by available data.
- **Transparent decisions:** Users should understand why a product is recommended.
- **Security by design:** User information must remain isolated and protected.
- **Reliable fallbacks:** The application should remain useful when an AI model or provider is unavailable.
- **Modular architecture:** New product categories and data providers should be easy to add.

---

## 🔮 Future Possibilities

- More e-commerce provider integrations.
- Smarter personalized recommendation models.
- Price-drop prediction using historical data.
- Voice-based shopping assistant.
- Browser-based product research.
- Advanced deal discovery and notification workflows.

---

## 👨‍💻 Author

**Jeevan**

AI & Machine Learning Engineering Student

- GitHub: [https://github.com/Jeevan-33](https://github.com/Jeevan-33)

---

## ⭐ Support the Project

If you find this project interesting, consider giving it a ⭐ on GitHub.

Contributions, ideas, and feedback are welcome!

\<p align="center">
&#x20; \<b>DealHunter — Hunt Smarter. Buy Better. 🚀\</b>
\</p>
