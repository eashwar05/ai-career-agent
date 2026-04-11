"""
Project Antigravity - Phase 2: AI Job Evaluator Engine
This script reads pending jobs from the local SQLite database,
evaluates them using Google Gemini (with fallback to Groq),
and updates the database with the decision ('PROCEED' or 'REJECT').
"""

import os
import sqlite3
import json
import time
import argparse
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
PROMPT_FILE = "phase2_evaluator_prompt.txt"

# 2. Database Upgrade
def upgrade_db_schema():
    """Adds necessary columns for Phase 2 evaluation if they don't exist."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    columns_to_add = [
        ("score", "INTEGER"),
        ("reason", "TEXT"),
        ("tailoring_keyword", "TEXT")
    ]
    for col_name, col_type in columns_to_add:
        try:
            cursor.execute(f"ALTER TABLE jobs ADD COLUMN {col_name} {col_type}")
        except sqlite3.OperationalError:
            pass  # Column already exists
    conn.commit()
    conn.close()

# 3. AI Setup & Evaluation
def evaluate_jobs(target_job_id=None):
    if not os.getenv("GEMINI_API_KEY"):
        print("Error: GEMINI_API_KEY is not set in the .env file.")
        return

    # Initialize Gemini client
    if USE_GENAI_SDK:
        gemini_client = genai.Client()
    else:
        genai_legacy.configure(api_key=os.environ["GEMINI_API_KEY"])
        gemini_model = genai_legacy.GenerativeModel('gemini-2.5-flash')

    # Initialize Groq client if key exists
    groq_client = None
    if os.getenv("GROQ_API_KEY"):
        groq_client = Groq(api_key=os.environ["GROQ_API_KEY"])
    else:
        print("Warning: GROQ_API_KEY is not set. Fallback to Groq won't be possible.")

    # Read the prompt and resume templates
    try:
        with open(PROMPT_FILE, "r", encoding="utf-8") as f:
            prompt_template = f.read()
        with open(RESUME_FILE, "r", encoding="utf-8") as f:
            resume_text = f.read()
    except FileNotFoundError as e:
        print(f"Required file missing: {e}")
        print("Please ensure resume.txt and phase2_evaluator_prompt.txt are in the same folder.")
        return

    # Connect to Database
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # Enables column access by name (e.g. job['title'])
    cursor = conn.cursor()

    # Fetch jobs that need evaluation
    if target_job_id:
        cursor.execute("SELECT id, job_id, title, description FROM jobs WHERE id = ?", (target_job_id,))
    else:
        cursor.execute("SELECT id, job_id, title, description FROM jobs WHERE status = 'pending_review'")
    pending_jobs = cursor.fetchall()
    
    if not pending_jobs:
        print("No 'pending_review' jobs found in the database.")
        print("Make sure you've successfully run phase1_ingestion.py first!")
        return

    print(f"Found {len(pending_jobs)} jobs pending review. Initiating AI Evaluation Loop...\n")

    processed_count = 0
    proceed_count = 0
    reject_count = 0

    use_groq = False
    consecutive_gemini_fails = 0

    for job in pending_jobs:
        job_id = job['job_id']
        title = job['title']
        description = job['description']
        db_id = job['id']

        print(f"[Evaluating] {title}")

        # Construct the final prompt by replacing the placeholders
        final_prompt = prompt_template.replace("{resume_text}", resume_text)
        final_prompt = final_prompt.replace("{job_title}", title)
        
        safe_description = description if description else "No description provided."
        final_prompt = final_prompt.replace("{job_description}", safe_description)

        max_retries = 3
        for attempt in range(max_retries):
            try:
                if not use_groq:
                    # ====== GEMINI LOGIC ======
                    if USE_GENAI_SDK:
                        response = gemini_client.models.generate_content(
                            model='gemini-2.5-flash',
                            contents=final_prompt,
                            config=types.GenerateContentConfig(
                                response_mime_type="application/json",
                            )
                        )
                        raw_json = response.text
                    else:
                        response = gemini_model.generate_content(
                            final_prompt,
                            generation_config=genai_legacy.types.GenerationConfig(
                                response_mime_type="application/json",
                            )
                        )
                        raw_json = response.text
                else:
                    # ====== GROQ LOGIC ======
                    prompt_to_send = final_prompt + "\nIMPORTANT: Return ONLY a valid JSON object."
                    chat_completion = groq_client.chat.completions.create(
                        messages=[{"role": "user", "content": prompt_to_send}],
                        model="llama-3.3-70b-versatile",
                        response_format={"type": "json_object"},
                        temperature=0.2,
                    )
                    raw_json = chat_completion.choices[0].message.content

                # Very safely clean up standard markdown blocks in case the LLM ignores strict JSON rules
                raw_json = raw_json.strip()
                if raw_json.startswith("```json"):
                    raw_json = raw_json[7:]
                if raw_json.endswith("```"):
                    raw_json = raw_json[:-3]

                # Parse JSON
                eval_data = json.loads(raw_json)

                # Extract evaluator data
                score = eval_data.get('score', 0)
                decision = eval_data.get('decision', 'REJECT').upper()
                reason = eval_data.get('reason', '')
                keyword = eval_data.get('tailoring_keyword', '')

                # Ensure valid routing
                if decision not in ['PROCEED', 'REJECT']:
                    decision = 'PROCEED' if score > 75 else 'REJECT'

                # Update Database status and metadata
                cursor.execute('''
                    UPDATE jobs 
                    SET status = ?, score = ?, reason = ?, tailoring_keyword = ?
                    WHERE id = ?
                ''', (decision, score, reason, keyword, db_id))
                
                conn.commit()
                
                print(f" -> Result: {decision} (Score: {score})")
                print(f" -> Reason: {reason}\n")
                
                if decision == 'PROCEED':
                    proceed_count += 1
                else:
                    reject_count += 1

                processed_count += 1
                consecutive_gemini_fails = 0 # reset on successful API call

                # Sleep (Heavy for Gemini, Light for Groq)
                time.sleep(13 if not use_groq else 2)
                break # Success, break out of retry loop

            except Exception as e:
                error_str = str(e)
                if not use_groq and ("429" in error_str or "Quota" in error_str):
                    consecutive_gemini_fails += 1
                    if consecutive_gemini_fails >= 2 and groq_client:
                        print(f" -> Gemini API heavily rate limited ({consecutive_gemini_fails} times). Switching permanently to Groq API...")
                        use_groq = True
                        continue # immediately retry the same job with Groq
                    else:
                        print(f" -> Gemini Rate limit hit! Waiting 25 seconds before retrying...")
                        time.sleep(25)
                elif use_groq and ("429" in error_str or "rate limit" in error_str.lower()):
                    print(f" -> Groq Rate limit hit! Waiting 15 seconds before retrying...")
                    time.sleep(15)
                else:
                    print(f" -> AI Error during evaluation for {title}: {e}\n")
                    break # Non-recoverable error

    conn.close()

    # Summary
    print("="*40)
    print(" PHASE 2 EVALUATION COMPLETE")
    print("="*40)
    print(f" Total Evaluated : {processed_count}")
    print(f" PROCEED         : {proceed_count}")
    print(f" REJECT          : {reject_count}")
    print("="*40 + "\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phase 2: AI Job Evaluator")
    parser.add_argument("--job_id", type=int, help="Target a specific job ID")
    args = parser.parse_args()
    
    upgrade_db_schema()
    evaluate_jobs(target_job_id=args.job_id)
