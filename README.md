# AI Career Agent (Project Antigravity)

AI Career Agent is a state-of-the-art, autonomous job application pipeline designed to streamline the job search process. By leveraging advanced AI models (Gemini, Groq) and browser automation (Playwright), it handles everything from job discovery to interview preparation.

## 🚀 Features

-   **Autonomous Ingestion**: Automatically fetches job listings from multiple sources (Active Jobs DB, JSearch) via RapidAPI.
-   **AI-Powered Evaluation**: Analyzes job descriptions against your resume and calculates a "Match Score" with detailed reasoning.
-   **Dynamic Resume Tailoring**: Automatically generates professional, PDF-ready resumes tailored to specific job descriptions using HTML/CSS templates.
-   **Intelligent Autofill Engine**: Uses a dual-AI strategy to map and fill complex job application forms with 90%+ accuracy.
-   **Interview Battle Plans**: Generates custom interview preparation guides, including company research and predicted questions.
-   **Unified Command Center**: A modern React-based dashboard to monitor progress, view analytics, and trigger pipeline phases.

## 🛠️ Tech Stack

-   **Backend**: FastAPI (Python), SQLite
-   **Frontend**: React (Vite), Tailwind CSS, Lucide Icons
-   **AI Orchestration**: Google Gemini 1.5 Pro/Flash, Groq (Llama 3)
-   **Automation**: Playwright (Headed browser automation)
-   **Data Ingestion**: RapidAPI (Active Jobs DB, JSearch)

## 📂 Project Structure

```text
├── dashboard/              # React frontend application
├── resumes/                # Generated PDF resumes
├── main.py                 # FastAPI backend server
├── phase1_ingestion.py     # Job fetching engine
├── phase2_evaluator.py     # AI job matching & scoring
├── phase3_tailor.py        # PDF Resume generation
├── phase5_autofill.py      # Playwright form-filling logic
├── phase5_dispatcher.py    # Job application manager
├── phase6_prep.py          # Interview prep generator
├── resume.txt              # Your base resume (source data)
├── resume_template.html    # HTML/CSS template for PDF resumes
└── antigravity.db          # persistent SQLite database
```

## 🚦 Getting Started

### Prerequisites

-   Python 3.10+
-   Node.js 18+
-   [RapidAPI Key](https://rapidapi.com/) (for Active Jobs DB & JSearch)
-   [Google Gemini API Key](https://aistudio.google.com/)

### Installation

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-username/ai-career-agent.git
    cd ai-career-agent
    ```

2.  **Setup Backend**:
    ```bash
    pip install -r requirements.txt
    playwright install chromium
    ```

3.  **Setup Frontend**:
    ```bash
    cd dashboard
    npm install
    ```

4.  **Configure Environment**:
    Create a `.env` file in the root directory:
    ```env
    GEMINI_API_KEY=your_key
    GROQ_API_KEY=your_key
    RAPIDAPI_KEY=your_key
    ```

### Running the Application

1.  **Start the Backend**:
    ```bash
    python main.py
    ```

2.  **Start the Frontend**:
    ```bash
    cd dashboard
    npm run dev
    ```

3.  Access the Command Center at `http://localhost:5173`.

## 🔄 The Pipeline

1.  **Ingestion**: Scans APIs for new "Software/AI Engineer" roles in India.
2.  **Evaluation**: Matches jobs against your `resume.txt` using Gemini.
3.  **Tailoring**: Creates a custom PDF in the `resumes/` folder.
4.  **Autofill**: Opens the job portal and fills the application form.
5.  **Prep**: Generates a battle plan for scheduled interviews.

---
*Built with ❤️ by Project Antigravity Team*
