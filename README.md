# SupportFlow AI

**An AI-powered customer support conversational assistant with intent classification, FAQ retrieval, conversation persistence, and browser-based voice interaction.**

SupportFlow AI is a full-stack customer support prototype designed to demonstrate how AI can help automate common customer service interactions. It combines a React chat interface, FastAPI backend, Gemini-powered intent classification, a local FAQ knowledge base, and SQLite conversation history.

## Application Screenshots

### 1. SupportFlow AI — Main Chat Interface

![SupportFlow AI Chat Interface](docs/screenshots/supportflow-chat1.png.png)

The main customer support interface showing the welcome message, order tracking, return requests, detected intents, and support-topic panel.

### 2. Conversation and Voice Interaction

![SupportFlow AI Voice Interaction](docs/screenshots/supportflow-chat2.png.png)

Demonstrates multi-message conversations, intent classification, microphone input, and browser-based speech output.

## Features

- **AI Intent Classification:** Uses Google Gemini to identify customer support intents.
- **FAQ-Based Responses:** Retrieves relevant answers from a structured knowledge base.
- **Conversation Management:** Creates and maintains conversation history.
- **Persistent Storage:** Stores conversations and messages in SQLite.
- **Human Escalation:** Identifies requests that require human support.
- **Voice Input:** Uses browser speech recognition where supported.
- **Voice Output:** Reads assistant responses aloud using browser speech synthesis.
- **REST API:** Exposes chat functionality through FastAPI.
- **Docker Support:** Runs the frontend and backend using Docker Compose.
- **Automated Testing:** Includes backend tests and frontend lint/build checks.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI, Pydantic |
| AI | Google Gemini API |
| Knowledge Base | JSON |
| Database | SQLite |
| Voice | Web Speech API |
| Testing | Pytest, Oxlint |
| Deployment | Docker, Docker Compose, Nginx |
| Version Control | Git, GitHub |

## Architecture

```mermaid
flowchart TD
    A[Customer] --> B[React Chat Interface]
    B --> C[FastAPI Backend]
    C --> D[Gemini Intent Classifier]
    D --> E{Detected Intent}
    E -->|FAQ Request| F[Knowledge Base Retrieval]
    E -->|Human Support| G[Escalation Flag]
    E -->|Other or Uncertain| H[Fallback Response]
    F --> I[Response Processing]
    G --> I
    H --> I
    I --> J[SQLite Conversation Storage]
    I --> C
    C --> B
    B --> K[Browser Speech Output]
    L[Browser Speech Recognition] --> B
```

## Project Structure

```text
supportflow-ai/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── conversation/
│   │   ├── core/
│   │   ├── models/
│   │   ├── services/
│   │   └── main.py
│   └── tests/
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── Dockerfile
│   └── package.json
│
├── knowledge_base/
│   └── faqs.json
│
├── data/
├── docs/
│   └── screenshots/
│       ├── supportflow-chat1.png.webp
│       └── supportflow-chat2.png.webp
│
├── Dockerfile
├── compose.yaml
├── pyproject.toml
├── .dockerignore
├── .gitignore
└── README.md
```

## Supported Customer Intents

The classifier currently supports:

1. `order_status`
2. `refund_request`
3. `product_information`
4. `complaint`
5. `human_escalation`
6. `unknown`

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js and npm
- Google Gemini API key
- Docker Desktop (optional, for containerized execution)

### 1. Clone the repository

```bash
git clone https://github.com/1616piyu/supportflow-ai.git
cd supportflow-ai
```

### 2. Configure environment variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_configured_gemini_model
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Never commit `.env` or expose API keys.

### 3. Install backend dependencies

```bash
python -m venv .venv
```

Activate the environment:

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -e ".[dev]"
```

### 4. Start the backend

```bash
python -m uvicorn app.main:app --app-dir backend --reload
```

Backend: `http://localhost:8000`

API documentation: `http://localhost:8000/docs`

### 5. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend: `http://localhost:5173`

## Docker Deployment

The project supports containerized execution using Docker Compose.

Build and start:

```bash
docker compose up -d --build
```

Access the application:

| Component | URL |
|---|---|
| Frontend | http://localhost:8080 |
| Backend | http://localhost:8001 |
| API Documentation | http://localhost:8001/docs |
| Health Check | http://localhost:8001/health |

Check container status:

```bash
docker compose ps
```

View logs:

```bash
docker compose logs -f
```

Stop containers:

```bash
docker compose down
```

The SQLite database is stored in a Docker named volume to preserve conversation data across container restarts. Avoid `docker compose down -v` if you want to retain that data.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | Backend health check |
| POST | `/api/v1/chat` | Submit a customer message |

### Example Chat Request

```json
{
  "message": "How can I track my order?"
}
```

### Example Response

```json
{
  "conversation_id": "example-conversation-id",
  "intent": "order_status",
  "confidence": 0.98,
  "response": "Customers can track their order using the tracking link provided in their order confirmation or shipping notification.",
  "needs_human": false,
  "next_action": "faq_answered"
}
```

The response is illustrative; actual confidence scores and conversation IDs vary.

## Testing

### Backend

```bash
python -m pytest backend/tests -v
```

Latest verified backend result:

**61 tests passed.**

### Frontend

```bash
cd frontend
npm run lint
npm run build
```

Latest verified results:

- Oxlint: 0 warnings and 0 errors.
- Production build: successful.

## Voice Capabilities

SupportFlow AI includes browser-based speech capabilities:

- Speech recognition to capture customer messages.
- Speech synthesis to read assistant responses aloud.
- Voice controls within the chat interface.

Voice functionality depends on browser support and permissions. It is not a telephony-grade voice system.

## Current Limitations

This project is a working prototype, not a production enterprise contact-center platform.

- No telephony or IVR integration.
- No live human-agent routing or CRM integration.
- Order and refund workflows are simulated.
- Browser voice capabilities are not equivalent to production speech infrastructure.
- Intent classification currently does not incorporate full prior conversation context.
- FAQ responses depend on the configured local knowledge base.

## Future Improvements

- WebSocket-based real-time communication.
- Production speech-to-text and text-to-speech integration.
- Telephony and IVR integration.
- Live agent handoff and CRM connectivity.
- Context-aware multi-turn conversation handling.
- Conversation analytics and monitoring.
- Cloud deployment with production-grade database infrastructure.

## Author

**Piyush Pratap Singh**

- GitHub: https://github.com/1616piyu
- LinkedIn: https://www.linkedin.com/in/piyush-pratap-singh-22995029a/

---

*Built as a full-stack AI customer support engineering project.*