"""
Project Antigravity - Phase 6: The Closer (Interview Preparation Guide Generator)
This script generates a comprehensive, company-specific interview "Battle Plan"
for jobs where the application status is 'APPLIED'.

Priorities: 1. Cerebras, 2. Gemini, 3. Groq
"""

import os
import sqlite3
import re
import time
import requests
import argparse
from pathlib import Path
from dotenv import load_dotenv

# Try importing the new google-genai SDK, fallback to google-generativeai
try:
    from google import genai
    from google.genai import types
    USE_GENAI_SDK = True
except ImportError:
    USE_GENAI_SDK = False
    import google.generativeai as genai_legacy

from groq import Groq

# 1. Environment Setup
load_dotenv()
DB_NAME = "antigravity.db"
RESUME_FILE = "resume.txt"
OUTPUT_DIR = Path("interview_prep")

# Ensure output directory exists
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def get_applied_jobs(target_job_id=None):
    """Fetches jobs from the database with status 'APPLIED' or specific job_id."""
    try:
        conn = sqlite3.connect(DB_NAME)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        if target_job_id:
            cursor.execute("SELECT company_name, title, description FROM jobs WHERE id = ?", (target_job_id,))
        else:
            cursor.execute("SELECT company_name, title, description FROM jobs WHERE status = 'APPLIED'")
        jobs = cursor.fetchall()
        conn.close()
        return jobs
    except Exception as e:
        print(f"[ERROR] Database connection failed: {e}")
        return []

def get_resume_content():
    """Reads the local resume.txt file."""
    try:
        with open(RESUME_FILE, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        print(f"[ERROR] {RESUME_FILE} not found. Please ensure it exists.")
        return None

def call_cerebras(prompt):
    """Calls the Cerebras API using requests."""
    api_key = os.getenv("CEREBRAS_API_KEY", "").strip()
    if not api_key:
        return None
    
    url = "https://api.cerebras.ai/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    payload = {
        "model": "llama3.1-8b",
        "messages": [
            {"role": "system", "content": "You are a professional hiring manager and interview coach."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 4000
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()
        return data['choices'][0]['message']['content']
    except Exception as e:
        print(f" -> Cerebras Error: {e}")
        return None

def generate_prep_guide(target_job_id=None):
    # API Keys & Clients
    gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
    groq_api_key = os.getenv("GROQ_API_KEY", "").strip()
    cerebras_api_key = os.getenv("CEREBRAS_API_KEY", "").strip()

    # Initialize Gemini
    gemini_client = None
    gemini_model = None
    if gemini_api_key:
        if USE_GENAI_SDK:
            gemini_client = genai.Client(api_key=gemini_api_key)
        else:
            genai_legacy.configure(api_key=gemini_api_key)
            gemini_model = genai_legacy.GenerativeModel('gemini-2.0-flash')

    # Initialize Groq
    groq_client = None
    if groq_api_key:
        groq_client = Groq(api_key=groq_api_key)

    # Load resources
    resume_text = get_resume_content()
    if not resume_text:
        return

    jobs = get_applied_jobs(target_job_id=target_job_id)
    if not jobs:
        print("[INFO] No jobs found with status 'APPLIED'. Nothing to do.")
        return

    print(f"\n[PHASE 6] Found {len(jobs)} applied jobs. Generating Battle Plans...\n")

    for i, job in enumerate(jobs, 1):
        company = job['company_name']
        title = job['title']
        description = job['description'] or "No description available."
        
        print(f"[{i}/{len(jobs)}] Generating Guide for {title} @ {company}...")

        prompt = f"""
ROLE: You are a Senior Hiring Manager and Career Strategist at {company}.
TASK: Generate a comprehensive, company-specific interview "Battle Plan" for a candidate applying for the role of "{title}".

CANDIDATE RESUME:
{resume_text}

JOB DESCRIPTION:
{description}

INSTRUCTIONS:
The output must be a Markdown file with these exact sections and styles:

# The 30-Second Pitch
A tailored "Tell me about yourself" script that connects the candidate's ECE background and specific projects (like the Email Management System or Trader Behavior Analysis) directly to the company’s mission.

# Technical Drill-Down
5-7 "Hard" technical questions based on the stack mentioned in the Job Description (e.g., if it mentions FastAPI, ask about dependency injection or asynchronous middleware).

# The Project "Grit" Test
3 questions designed to probe the candidate’s actual contribution to their projects (e.g., "Explain the RBAC logic in your Finance Tracker" or "How did you handle the LLaMA-3 fine-tuning for the Job Suggester?").

# The Killer Questions
2 unique, high-level questions for the candidate to ask the interviewer that demonstrate deep domain interest in the company's product or engineering scale.

Output as RAW Markdown text.
"""

        guide_markdown = None
        
        # Priority 1: Cerebras
        if cerebras_api_key:
            print("  [TRY] Cerebras (Primary)...")
            guide_markdown = call_cerebras(prompt)
        
        # Priority 2: Gemini (First Fallback)
        if not guide_markdown and gemini_api_key:
            print("  [TRY] Gemini (Fallback 1)...")
            try:
                if USE_GENAI_SDK and gemini_client:
                    response = gemini_client.models.generate_content(model='gemini-2.0-flash', contents=prompt)
                    guide_markdown = response.text
                elif gemini_model:
                    response = gemini_model.generate_content(prompt)
                    guide_markdown = response.text
            except Exception as e:
                print(f" -> Gemini Error: {e}")

        # Priority 3: Groq (Second Fallback)
        if not guide_markdown and groq_client:
            print("  [TRY] Groq (Fallback 2)...")
            try:
                chat_completion = groq_client.chat.completions.create(
                    messages=[{"role": "user", "content": prompt}],
                    model="llama-3.3-70b-versatile",
                    temperature=0.7,
                )
                guide_markdown = chat_completion.choices[0].message.content
            except Exception as e:
                print(f" -> Groq Error: {e}")

        if guide_markdown:
            # Save file
            safe_company = re.sub(r'[\\/*?:"<>|]', "", company).replace(" ", "_").strip()
            if not safe_company: safe_company = "Unknown_Company"
            file_name = f"Prep_{safe_company}.md"
            file_path = OUTPUT_DIR / file_name
            
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(guide_markdown)
            
            print(f" -> Successfully saved: {file_name}")
        else:
            print(f" -> [FAILED] All AI providers failed for {company}.")
            
    print(f"\n[PHASE 6] Complete! Guides are located in the /{OUTPUT_DIR} folder.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phase 6: Interview Prep Guide Generator")
    parser.add_argument("--job_id", type=int, help="Target a specific job ID")
    args = parser.parse_args()
    
    generate_prep_guide(target_job_id=args.job_id)
