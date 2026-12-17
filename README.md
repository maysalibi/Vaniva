# VANIVA
### Your personal AI. Beyond conversation.

**Vaniva** is a cross-platform personal AI assistant designed to bridge the gap between conversational intelligence and real-world digital interaction.

Rather than functioning as just another chatbot, Vaniva aims to become a practical digital companion: one that understands requests, manages personal information, interacts with the local environment, and helps simplify everyday workflows.

Built around a modular architecture, Vaniva combines an AI-powered backend, a Windows desktop application, persistent local storage, and an Android foundation.

---

## ✦ Vision

The idea behind Vaniva is simple:

**An assistant should do more than answer. It should help you get things done.**

The project explores the intersection of conversational AI, voice interaction, local system integration, and personal productivity, with an emphasis on modularity, controlled execution, and privacy-conscious design.

## Features

### Conversational intelligence
- Natural-language interaction through a dedicated chat interface.
- Rule-based intent handling.
- Optional integration with OpenAI-compatible language models.
- Local functionality available without an AI API key.

### Personal productivity
- Create, retrieve, update, and delete notes.
- Create and manage persistent reminders.
- Store application data using SQLite.
- Backend foundations for conversations, messages, tasks, and memory.

### Desktop interaction
- Open applications, URLs, and local paths.
- Search for files within predefined, permitted directories.
- Open selected files.
- Optional voice input and text-to-speech.

### Voice capabilities
- Optional microphone-based speech recognition.
- Optional text-to-speech using local speech engines.
- Foundation for future wake-word interaction.

### Environmental awareness
- Retrieve current weather information through Open-Meteo.
- Access local date and time.
- Expose backend health and metadata endpoints.

### Security foundations
- Local API authentication using a dedicated token.
- Environment-based API key configuration.
- Protected local API endpoints.
- Restricted file-search directories.
- Separation between application logic and local system operations.

---

## Architecture

Vaniva follows a modular architecture that separates the application interface, backend services, data persistence, and platform-specific integrations.

| Component | Technology | Purpose |
|---|---|---|
| Backend | Python, FastAPI | API and application logic |
| Database | SQLite, SQLAlchemy | Persistent data storage |
| Desktop | Python, Tkinter | Windows interface |
| AI integration | OpenAI-compatible API | Language-model responses |
| Voice | SpeechRecognition, pyttsx3 | Optional speech interaction |
| Android | Kotlin, Jetpack Compose | Mobile application foundation |
| Weather | Open-Meteo | Weather information |

### Project structure

```text
Vaniva/
│
├── android/              # Android application foundation
├── backend/              # FastAPI backend and services
├── data/                 # Application data
├── data_test/            # Test data
├── docs/                 # Architecture and roadmap
├── windows/              # Windows-related components
├── windows_agent/        # Windows desktop application
│
├── .env.example          # Environment configuration template
├── .gitignore
├── config.json
├── doctor.py             # Environment diagnostics
├── requirements.txt
│
├── START_VANIVA.bat      # Main startup script
├── run_backend.bat       # Backend launcher
├── run_windows_mvp.bat   # Desktop application launcher
│
└── README.md
```

---

## Getting Started

### Prerequisites

- Windows 10/11
- Python installed and available in PATH
- Git
- An optional OpenAI-compatible API key for AI-powered responses

### 1. Clone the repository

```bash
git clone https://github.com/maysalibi/Vaniva.git
cd Vaniva
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

Activate it:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Run environment diagnostics

```powershell
python doctor.py
```

### 5. Launch Vaniva

The simplest method is to double-click:

```text
START_VANIVA.bat
```

Alternatively, start the components separately.

**Terminal 1 – Backend**

```powershell
run_backend.bat
```

**Terminal 2 – Windows desktop application**

```powershell
run_windows_mvp.bat
```

The backend API documentation is available at:

http://127.0.0.1:8000/docs

---

## Configuration

Vaniva supports optional AI integration through an OpenAI-compatible API.

Create a `.env` file from the provided template:

```powershell
Copy-Item .env.example .env
```

Configure the following variables:

```env
VANIVA_AI_API_KEY=your_api_key
VANIVA_AI_BASE_URL=https://api.openai.com/v1
VANIVA_AI_MODEL=gpt-4o-mini
```

Alternatively, configure the API key through the application's settings interface.

**Important:**
- API credentials should remain in your local environment.
- Never commit `.env` files or API keys.
- Restart the backend after changing configuration.
- Vaniva retains its rule-based functionality when no AI key is configured.

---

## Testing

The backend includes automated API tests.

Run the test suite using:

```powershell
pytest
```

The current repository documentation reports five passing backend tests.

---

## Development Roadmap

Vaniva is an evolving project. The current implementation establishes its backend and Windows MVP, while several capabilities remain under development.

| Area | Planned development |
|---|---|
| Windows | Production Tauri 2 application, installer, system tray, global hotkey |
| Voice | Local wake-word detection |
| Android | APK/AAB builds and native permissions |
| Productivity | Operating-system reminder notifications |
| Intelligence | Autonomous multi-step task planning |
| Automation | Browser and desktop interaction |
| Synchronization | Cross-device pairing and encrypted synchronization |
| Security | Expanded permission confirmation and audit interfaces |

For further technical details, see:

- `docs/ARCHITECTURE.md`
- `docs/ROADMAP.md`

---

## Design Philosophy

Vaniva is built around a few principles:

- **Practical intelligence:** AI should support meaningful actions, not just generate responses.
- **Modularity:** Individual components should evolve independently.
- **Privacy-conscious development:** Sensitive configuration and personal data should be handled carefully.
- **Controlled interaction:** Access to local resources should be constrained and deliberate.
- **Cross-platform ambition:** A consistent assistant experience across desktop and mobile.

---

## Project Status

**Current milestone:** Phase 1 — Foundation and Windows MVP.

The FastAPI backend and Windows desktop MVP are implemented. The Android component currently serves as a development scaffold and has not yet been verified as a complete build.

Vaniva is actively evolving, and its roadmap reflects the distinction between implemented functionality and future objectives.

---

## Author

**Mays Alibi**

Software Engineering & Information Systems

GitHub: [@maysalibi](https://github.com/maysalibi)

---

*Vaniva — Intelligence that moves beyond the screen.*
