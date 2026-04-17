"""
Project Antigravity - Phase 3: Resume Tailoring Agent
This script fetches 'PROCEED' jobs from the database, tailors the resume 
Experience and Projects sections using Google Gemini (with fallback to Groq), 
templates the result into a professional HTML layout using Jinja2, 
and generates PDFs via WeasyPrint.
"""

import os
import sqlite3
import re
import json
import time
import argparse
from pathlib import Path
from dotenv import load_dotenv

import jinja2

# Import Playwright for flawless headless PDF generation
try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_OK = True
except ImportError:
    PLAYWRIGHT_OK = False
    print("\n[WARNING] Playwright is not installed. Run: pip install playwright && playwright install chromium")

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
TEMPLATE_FILE = "resume_template.html"
OUTPUT_DIR = Path("resumes")

# Ensure output directory exists
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def generate_resumes(target_job_id=None):
    if not os.getenv("GEMINI_API_KEY"):
        print("Error: GEMINI_API_KEY is not set in the .env file.")
        return

    # Initialize Gemini client
    if USE_GENAI_SDK:
        gemini_client = genai.Client()
    else:
        genai_legacy.configure(api_key=os.environ["GEMINI_API_KEY"])
        gemini_model = genai_legacy.GenerativeModel('gemini-2.5-flash')

    # Initialize Groq client
    groq_client = None
    if os.getenv("GROQ_API_KEY"):
        groq_client = Groq(api_key=os.environ["GROQ_API_KEY"])

    # Load resources
    try:
        with open(TEMPLATE_FILE, "r", encoding="utf-8") as f:
            template_str = f.read()
            html_template = jinja2.Template(template_str)
            
        with open(RESUME_FILE, "r", encoding="utf-8") as f:
            base_resume = f.read()
    except FileNotFoundError as e:
        print(f"File missing: {e}. Please ensure {TEMPLATE_FILE} and {RESUME_FILE} exist.")
        return

    # Connect to DB
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Fetch jobs that were approved in Phase 2
    if target_job_id:
        cursor.execute("SELECT id, job_id, company_name, title, description, tailoring_keyword FROM jobs WHERE id = ?", (target_job_id,))
    else:
        cursor.execute("SELECT id, job_id, company_name, title, description, tailoring_keyword FROM jobs WHERE status = 'PROCEED'")
    approved_jobs = cursor.fetchall()
    
    if not approved_jobs:
        print("No jobs found with status 'PROCEED'.")
        return

    print(f"Starting Phase 3: Tailoring {len(approved_jobs)} resumes...\n")

    use_groq = False
    consecutive_gemini_fails = 0

    for job in approved_jobs:
        db_id = job['id']
        company = job['company_name']
        title = job['title']
        description = job['description'] if job['description'] else "No description available."
        
        # Clean company and title strings for the filename
        safe_company = re.sub(r'[\\/*?:"<>|]', "", company).replace(" ", "_")
        safe_title = re.sub(r'[\\/*?:"<>|]', "", title).replace(" ", "_")
        file_prefix = f"Resume_{safe_company}_{safe_title}"

        print(f"Tailoring for: {title} @ {company}")

        prompt_payload = f"""
ROLE: You are an expert Career Coach for High-End Engineering roles.
TASK: Tailor the provided Resume for a specific Job Description.

CONSTRAINTS:
- DO NOT rewrite, paraphrase, or edit any bullet points. Copy them from the base resume VERBATIM.
- Select EXACTLY the 3 BEST-SUITED projects for this job role. Do not include more than 3 projects.
- Include ALL professional experiences.
- Copy ALL the corresponding bullet points for the chosen projects and experiences EXACTLY as they appear in the BASE_RESUME. Do not change a single word.

BASE_RESUME:
{base_resume}

TARGET_JOB: {title} at {company}.
JOB_DESCRIPTION: {description}

OUTPUT: Return ONLY a JSON object with this strict structure extracting fields natively from the resume text:
{{
    "summary": "A 3-line tailored summary",
    "experience": [
        {{ 
          "role": "Engineering Intern",
          "date": "May 2024 -- Jul 2024",
          "company": "Gantner Instruments",
          "location": "Perungudi, Chennai",
          "points": ["tailored point 1", "tailored point 2", "..."] 
        }},
        {{ 
          "role": "Design and Marketing Head",
          "date": "Jan 2024 -- Present",
          "company": "IEEE-VIT",
          "location": "Vellore, India",
          "points": ["tailored point 1", "..."] 
        }}
    ],
    "projects": [
        {{ 
          "name": "Email Management System",
          "tech_stack": "Python, CrewAI, Hugging Face, Pandas",
          "points": ["tailored point 1", "..."] 
        }},
        {{ 
          "name": "Job Suggester",
          "tech_stack": "Python, Llama-3, Transformers, NLP",
          "points": ["tailored point 1", "..."] 
        }}
    ]
}}
"""

        max_retries = 3
        success = False
        
        for attempt in range(max_retries):
            try:
                # 2. Tailor: Send DB Data to LLM
                if not use_groq:
                    # ===== GEMINI =====
                    if USE_GENAI_SDK:
                        response = gemini_client.models.generate_content(
                            model='gemini-2.5-flash',
                            contents=prompt_payload,
                            config=types.GenerateContentConfig(
                                response_mime_type="application/json",
                            )
                        )
                        tailored_output = response.text
                    else:
                        response = gemini_model.generate_content(
                            prompt_payload,
                            generation_config=genai_legacy.types.GenerationConfig(
                                response_mime_type="application/json",
                            )
                        )
                        tailored_output = response.text
                else:
                    # ===== GROQ =====
                    chat_completion = groq_client.chat.completions.create(
                        messages=[
                            {"role": "user", "content": prompt_payload}
                        ],
                        model="llama-3.3-70b-versatile",
                        response_format={"type": "json_object"},
                        temperature=0.2,
                    )
                    tailored_output = chat_completion.choices[0].message.content

                # Clean output
                tailored_output = tailored_output.strip()
                if tailored_output.startswith("```json"):
                    tailored_output = tailored_output[7:]
                elif tailored_output.startswith("```"):
                    tailored_output = tailored_output[3:]
                if tailored_output.endswith("```"):
                    tailored_output = tailored_output[:-3]

                # Parse JSON
                try:
                    eval_data = json.loads(tailored_output)
                except json.JSONDecodeError:
                    print(" -> AI did not return valid JSON.")
                    continue

                # 3. Template: Inject heavily optimized data via Jinja2
                final_html = html_template.render(
                    summary=eval_data.get('summary', ''),
                    experience=eval_data.get('experience', []),
                    projects=eval_data.get('projects', [])
                )

                # 4. Render output file natively via Playwright
                if PLAYWRIGHT_OK:
                    pdf_path = str(OUTPUT_DIR / f"{file_prefix}.pdf")
                    with sync_playwright() as p:
                        browser = p.chromium.launch(headless=True)
                        page = browser.new_page()
                        page.set_content(final_html)
                        page.pdf(path=pdf_path, prefer_css_page_size=True, print_background=True)
                        browser.close()
                    print(f" -> Saved Flawless PDF: {pdf_path}")
                else:
                    html_path = OUTPUT_DIR / f"{file_prefix}.html"
                    with open(html_path, "w", encoding="utf-8") as f:
                        f.write(final_html)
                    print(f" -> Saved HTML Fallback: {html_path}")

                # 5. Database Update
                cursor.execute('''
                    UPDATE jobs 
                    SET status = 'RESUME_GENERATED'
                    WHERE id = ?
                ''', (db_id,))
                conn.commit()
                
                success = True
                consecutive_gemini_fails = 0 # reset on success
                time.sleep(13 if not use_groq else 2)
                break

            except Exception as e:
                error_str = str(e)
                is_gemini_rate_limit = not use_groq and ("429" in error_str or "Quota" in error_str)
                is_gemini_unavailable = not use_groq and ("503" in error_str or "UNAVAILABLE" in error_str)

                if is_gemini_rate_limit or is_gemini_unavailable:
                    consecutive_gemini_fails += 1
                    if consecutive_gemini_fails >= 2 and groq_client:
                        print(f" -> Gemini API unavailable/rate-limited ({consecutive_gemini_fails} times). Switching permanently to Groq API...")
                        use_groq = True
                        continue  # immediately retry with Groq
                    else:
                        wait = 30 * (2 ** attempt)  # exponential backoff: 30s, 60s, 120s
                        print(f" -> Gemini {'overloaded (503)' if is_gemini_unavailable else 'rate limited (429)'}! Waiting {wait}s before retrying (attempt {attempt + 1}/{max_retries})...")
                        time.sleep(wait)
                elif use_groq and ("429" in error_str or "rate limit" in error_str.lower()):
                    print(f" -> Groq Rate limit hit! Waiting 15 seconds before retrying...")
                    time.sleep(15)
                else:
                    print(f" -> Final Error processing resume for {title}: {e}")
                    break

        if not success:
            print(f" -> Failed to process resume for {title} after {max_retries} attempts.")

    conn.close()
    print("\nPhase 3 complete! Check the /resumes folder.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phase 3: Resume Tailoring Agent")
    parser.add_argument("--job_id", type=int, help="Target a specific job ID")
    args = parser.parse_args()
    
    generate_resumes(target_job_id=args.job_id)
