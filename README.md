# 🍔 Twiggy Genie – AI-Powered Food Ordering Assistant

Twiggy Genie is an AI-powered food ordering application that helps users discover restaurants, explore food menus, and place orders through a conversational chat interface.

The project integrates a Groq-powered AI agent with a FastAPI commerce backend and a Model Context Protocol (MCP) server to support intelligent food-ordering interactions.

## ✨ Key Features

- AI-powered conversational food ordering.
- Restaurant and food menu discovery.
- Vegetarian food recommendations.
- Dietary preferences and allergen-aware filtering.
- Budget-based food recommendations.
- Shopping cart and order management.
- Token-based API authentication.
- MCP-based communication between the AI agent and commerce API.

## 🛠️ Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, JavaScript, CSS |
| Backend | Python, FastAPI |
| AI Integration | Groq |
| Agent Communication | Model Context Protocol (MCP) |
| API Testing | Pytest |
| Development Tools | VS Code, Git, GitHub |

## 🏗️ Project Architecture

1. **React Frontend:** Provides the conversational user interface.
2. **AI Agent:** Understands user requests and generates responses using Groq.
3. **MCP Server:** Exposes commerce capabilities through MCP.
4. **FastAPI Backend:** Handles food data, authentication, and ordering operations.

## 🚀 Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/tchandana799/twiggy-genie.git
cd twiggy-genie
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file and add:

```env
GROQ_API_KEY=your_groq_api_key
```

### 4. Start the backend services

Run each command in a separate terminal.

**Commerce API**
```bash
python -m uvicorn backend.main:app --port 8000
```

**MCP Server**
```bash
python -m uvicorn mcp_server.server:app --port 8001
```

**AI Agent**
```bash
python -m uvicorn agent.genie:app --port 5000
```

### 5. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

## 🧪 Testing

Run automated tests:

```bash
python -m pytest -q tests
```

Run agent evaluations:

```bash
python -m evaluations.run_evals
```

## 🔐 API Authentication

The application supports token-based authentication and API endpoints for signup, login, and profile management.

API documentation is available at:

`http://127.0.0.1:8000/docs`

## ⚠️ Current Limitations

- Login screen is not yet integrated into the frontend.
- Response streaming is not implemented.
- Persistent order memory and live tracking push are not available.
- Delivery distance is calculated from the city centre.
- Application is currently intended for local development and is not deployed.

## 👩‍💻 Developer

**T. Chandana**

GitHub: https://github.com/tchandana799

---

*Twiggy Genie – Making food ordering smarter with AI!* 🍔

