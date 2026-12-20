# 🕵️ DealHunter — Autonomous AI Shopping Intelligence

> **Don't just search for products. Let AI hunt for the best deal.**

An Agentic AI-powered shopping intelligence platform that researches products, compares specifications, analyzes review evidence, evaluates seller reliability, and helps users make smarter purchasing decisions.

![Agentic AI](https://img.shields.io/badge/Agentic_AI-Multi--Agent-8A2BE2?style=for-the-badge)
![Development](https://img.shields.io/badge/Status-In_Development-orange?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-1C3C3C?style=for-the-badge)
![License](https://img.shields.io/badge/License-TBD-lightgrey?style=for-the-badge)

---

## ⚡ What is DealHunter?

Online shopping often means opening multiple websites, comparing dozens of products, checking reviews, tracking prices, and trying to figure out which option is actually worth buying.

**DealHunter aims to automate that entire decision-making process.**

Instead of simply returning a list of products, DealHunter uses a coordinated AI workflow to understand your requirements, research available options, compare evidence, and explain which products best match your needs.

### 🎯 Real-world example

Imagine asking:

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

**Less searching. Better decisions. Smarter shopping.**

---

## 🧠 Why Agentic AI?

A traditional shopping application mainly retrieves and displays products.

DealHunter is designed to go further.

It uses specialized AI workflow components that cooperate to accomplish a shopping objective.

### 🤖 Multi-Agent Architecture

| Agent | Responsibility |
|---|---|
| 🧠 Planner Agent | Understands user intent and extracts shopping requirements. |
| 🔎 Product Research Agent | Searches supported providers and collects product listings. |
| ⚖️ Comparison Agent | Compares specifications, prices, and product features. |
| ⭐ Review Intelligence Agent | Analyzes available review evidence and sentiment. |
| 🛡️ Trust & Reliability Agent | Evaluates seller/source evidence and data freshness. |
| 👤 User Preference Agent | Uses explicit preferences to personalize recommendations. |
| 🏆 Decision Agent | Applies constraints and transparent scoring to rank products. |

### 🔄 How DealHunter works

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

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| UI | Tailwind CSS, shadcn/ui |
| Backend | Python, FastAPI |
| AI Models | Ollama, Qwen |
| Agent Orchestration | LangGraph |
| AI Integrations | LangChain (optional) |
| Database | PostgreSQL |
| ORM & Migrations | SQLAlchemy, Alembic |
| Background Jobs | APScheduler |
| Testing | Pytest, HTTPX, Vitest |

---

## ✨ Features & Development Progress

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

*Progress indicators will be maintained as implementation and verification continue.*

---

## 🏆 Intelligent Product Ranking

DealHunter is designed to use a transparent scoring system rather than relying entirely on an LLM's opinion.

### Proposed scoring model

| Evaluation Factor | Weight |
|---|---:|
| Specification Match | 35% |
| Value for Money | 25% |
| User Preference Match | 15% |
| Review Evidence | 15% |
| Seller / Source Reliability | 10% |

Hard requirements, such as maximum budget or minimum RAM, are checked separately.

Missing information is treated as uncertainty rather than automatically receiving a perfect score.

> **Engineering principle:** Deterministic Python logic handles calculations and ranking. LLMs help interpret requirements and explain results.

---

## 🔐 Security & Reliability

DealHunter is designed with security and trustworthy recommendations in mind.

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

*The structure represents the intended architecture and may evolve during development.*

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

Activate on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Set up Ollama

Install Ollama:

https://ollama.com/

Download a supported model:

```bash
ollama pull qwen2.5:7b
```

Start the service:

```bash
ollama serve
```

Model selection depends on available system resources.

### 4. Configure environment variables

Create a local `.env` file using `.env.example` as a reference.

Never publish API keys, passwords, or credentials.

### 5. Run the backend

```bash
uvicorn app.main:app --reload
```

Backend:

`http://localhost:8000`

Interactive API documentation:

`http://localhost:8000/docs`

### 6. Run the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend:

`http://localhost:5173`

*Setup commands and paths should be kept aligned with the actual implementation.*

---

## 🧪 Testing

Backend:

```bash
pytest
```

Frontend:

```bash
npm test
```

Testing covers agent workflows, product filtering, scoring logic, API endpoints, authentication, and user-data isolation as these components are implemented.

---

## 🗺️ Development Roadmap

| Phase | Milestone |
|---|---|
| 00 | Architecture & Security Design |
| 01 | Project Foundation & Environment |
| 02 | Database & Authentication |
| 03 | Product Data & Provider Adapters |
| 04 | AI Requirement Planner |
| 05 | LangGraph Agent Workflow |
| 06 | Comparison, Verification & Ranking |
| 07 | Frontend Dashboard |
| 08 | Watchlists & Price Tracking |
| 09 | Testing, Deployment & Documentation |

---

## 💡 Engineering Principles

- **Agentic, not just conversational:** Perform useful multi-step work.
- **Evidence over assumptions:** Recommendations should be supported by available data.
- **Transparent decisions:** Explain why a product is recommended.
- **Security by design:** Protect and isolate user information.
- **Reliable fallbacks:** Remain useful when a model or provider is unavailable.
- **Modular architecture:** Make new product categories and providers easy to add.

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

- GitHub: [Jeevan-33](https://github.com/Jeevan-33)

---

## ⭐ Support the Project

If you find this project interesting, consider giving it a ⭐ on GitHub.

Contributions, ideas, and feedback are welcome!

---

<p align="center">

**🕵️ DealHunter**

*Hunt Smarter. Buy Better. 🚀*

</p>
