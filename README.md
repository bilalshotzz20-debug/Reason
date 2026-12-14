# REASON AI — AI Health Information Companion

REASON AI is an AI-powered health information companion built with Python and Streamlit. It helps users explore general health information, interact with an AI health assistant, and understand information extracted from medical PDF reports.

The project features a modern, Flutter-inspired medical interface while retaining a Python-based Streamlit architecture.

## Key Features

- **AI Health Assistant:** Ask health-related questions and receive AI-generated educational information.
- **Medical Report Analyzer:** Upload PDF medical reports and analyze their extractable text.
- **Health History:** View temporary conversation and health-related session history.
- **Emergency SOS:** Emergency warning detection for potentially serious symptoms, with a manually accessible SOS option.
- **PDF Export:** Export supported information as PDF.
- **Modern Medical UI/UX:** Responsive, Flutter-inspired interface with a clean blue, white and teal visual theme.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | Streamlit, Custom CSS |
| Backend | Python |
| AI Integration | Groq API |
| AI Model | openai/gpt-oss-120b |
| PDF Processing | pypdf |
| PDF Generation | fpdf2 |
| Deployment | Streamlit Community Cloud |
| Version Control | GitHub |

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd YOUR_PROJECT_FOLDER
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure your Groq API key

Create `.streamlit/secrets.toml`:

```toml
GROQ_API_KEY = "your_groq_api_key"
```

Never upload your real API key to GitHub.

### 4. Run the application

```bash
streamlit run app.py
```

## Project Structure

```text
REASON-AI/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── .streamlit/
    └── secrets.toml.example
```

## Safety and Limitations

- REASON AI provides general health information, not a medical diagnosis.
- It does not replace a qualified healthcare professional.
- Emergency detection is a basic warning mechanism, not a medical-grade triage system. It may miss emergencies or produce false alerts.
- In a suspected emergency, contact local emergency services immediately. Do not wait for the application.
- The application does not automatically call an ambulance, transmit GPS coordinates, or continuously monitor patients.
- Session history is temporary and should not be treated as a permanent medical record.
- Scanned PDFs without extractable text may require OCR, which is not included in the current implementation.

## Deployment

The application can be deployed using Streamlit Community Cloud by connecting the GitHub repository and configuring `GROQ_API_KEY` in the app's Secrets settings.

## Project Goal

To make general health information easier to access through an AI-powered interface, document analysis tools, and a user-friendly medical application experience.

**Disclaimer:** REASON AI is an educational project and is not intended to diagnose, treat, cure, or prevent any disease.
