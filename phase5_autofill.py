"""
Project Antigravity - Phase 5 (Upgraded): Automated Application Autofill
This script uses Playwright to navigate to job application pages in a headed
browser, extracts form fields, uses Groq AI to intelligently map them, and
auto-fills personal details + uploads the tailored resume PDF.

The script does NOT click "Submit" — it waits for the user to verify and submit.

Tech Stack: playwright, groq, sqlite3, json, time, random, pathlib
"""

import os
import re
import sys
import json
import time
import random
import sqlite3
import argparse
import requests
from pathlib import Path
from dotenv import load_dotenv

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

# Try importing the new google-genai SDK, fallback to google-generativeai
try:
    from google import genai
    from google.genai import types
    USE_GENAI_SDK = True
except ImportError:
    USE_GENAI_SDK = False
    import google.generativeai as genai_legacy

from groq import Groq

# Force UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

# ── Environment & Configuration ──────────────────────────────────────────────
load_dotenv()

DB_NAME = "antigravity.db"
RESUME_DIR = Path("resumes")
TARGET_STATUS = "RESUME_GENERATED"
APPLIED_STATUS = "APPLIED"

# Personal details extracted from resume.txt — used to fill application forms
APPLICANT_DATA = {
    "full_name": "N Eashwar",
    "first_name": "Eashwar",
    "last_name": "N",
    "email": "neashwar05@gmail.com",
    "phone": "9035815691",
    "linkedin": "https://www.linkedin.com/in/neashwar05/",
    "github": "https://github.com/neashwar05",
    "location": "Vellore, India",
    "university": "Vellore Institute of Technology",
    "degree": "B.Tech in Electronics and Communication Engineering",
    "graduation_year": "2026",
}

# Initialize Gemini client
gemini_client = None
gemini_model = None
if os.getenv("GEMINI_API_KEY"):
    if USE_GENAI_SDK:
        gemini_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    else:
        genai_legacy.configure(api_key=os.environ["GEMINI_API_KEY"])
        gemini_model = genai_legacy.GenerativeModel('gemini-2.0-flash')

# Groq client for AI-powered field mapping
groq_client = None
if os.getenv("GROQ_API_KEY"):
    groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))


# ── Resume Path Resolver (reused from phase5_dispatcher) ─────────────────────
def resolve_resume_path(company_name: str, title: str) -> Path | None:
    """
    Resolves the tailored resume PDF using Phase 3 naming convention:
        Resume_{SafeCompany}_{SafeTitle}.pdf
    Returns None if the file does not exist.
    """
    safe_company = re.sub(r'[\\/*?:"<>|]', "", company_name).replace(" ", "_")
    safe_title = re.sub(r'[\\/*?:"<>|]', "", title).replace(" ", "_")
    pdf_name = f"Resume_{safe_company}_{safe_title}.pdf"
    pdf_path = RESUME_DIR / pdf_name

    if pdf_path.exists():
        return pdf_path

    # Fallback naming scheme
    fallback_name = f"Resume_Eashwar_{safe_company}.pdf"
    fallback_path = RESUME_DIR / fallback_name
    if fallback_path.exists():
        return fallback_path

    return None


# ── Human-Like Delay ─────────────────────────────────────────────────────────
def human_delay(min_sec: float = 1.0, max_sec: float = 3.0):
    """Sleep for a random duration to mimic human interaction speed."""
    delay = random.uniform(min_sec, max_sec)
    time.sleep(delay)


# ── Form Field Extraction ────────────────────────────────────────────────────
def extract_form_fields(page) -> list[dict]:
    """
    Extracts all <input>, <textarea>, <select>, and associated <label> tags
    from the current page. Returns a list of dicts describing each field:
        { "tag", "type", "id", "name", "placeholder", "label_text", "selector" }
    """
    fields = page.evaluate("""
    () => {
        const results = [];
        
        // Helper: find the closest label for a given input element
        function findLabel(el) {
            // 1. Check for explicit <label for="...">
            if (el.id) {
                const label = document.querySelector(`label[for="${el.id}"]`);
                if (label) return label.innerText.trim();
            }
            // 2. Check for parent <label>
            const parentLabel = el.closest('label');
            if (parentLabel) return parentLabel.innerText.trim();
            // 3. Check for aria-label
            if (el.getAttribute('aria-label')) return el.getAttribute('aria-label');
            // 4. Check preceding sibling text
            const prev = el.previousElementSibling;
            if (prev && (prev.tagName === 'LABEL' || prev.tagName === 'SPAN' || prev.tagName === 'DIV')) {
                return prev.innerText.trim();
            }
            return '';
        }

        // Build a robust CSS selector for a given element
        function buildSelector(el) {
            if (el.id) return `#${CSS.escape(el.id)}`;
            if (el.name) return `${el.tagName.toLowerCase()}[name="${CSS.escape(el.name)}"]`;
            if (el.getAttribute('aria-label')) return `${el.tagName.toLowerCase()}[aria-label="${CSS.escape(el.getAttribute('aria-label'))}"]`;
            return null;
        }

        // Gather inputs, textareas, and selects
        const elements = document.querySelectorAll('input, textarea, select');
        for (const el of elements) {
            const type = (el.getAttribute('type') || el.tagName.toLowerCase()).toLowerCase();
            // Skip hidden, submit, button, and CSRF-type fields
            if (['hidden', 'submit', 'button', 'reset', 'image'].includes(type)) continue;
            
            const selector = buildSelector(el);
            if (!selector) continue;

            results.push({
                tag: el.tagName.toLowerCase(),
                type: type,
                id: el.id || '',
                name: el.name || '',
                placeholder: el.placeholder || '',
                label_text: findLabel(el),
                selector: selector,
                required: el.required || false
            });
        }
        return results;
    }
    """)
    return fields


# ── AI-Powered Field Mapping ─────────────────────────────────────────────────
def ai_map_fields(fields: list[dict]) -> dict:
    """
    Sends extracted form field metadata to AI and asks it to return
    a JSON mapping: { applicant_data_key: css_selector }.

    Tries Gemini first, falls back to Groq if needed.
    """
    fields_description = json.dumps(fields, indent=2)

    prompt = f"""You are an expert at analyzing HTML job application forms.
Below is a JSON array describing form fields extracted from a job application page.
Each field has: tag, type, id, name, placeholder, label_text, selector, required.

FORM FIELDS:
{fields_description}

APPLICANT DATA KEYS:
- full_name: The applicant's full name
- first_name: First name only
- last_name: Last name / surname only
- email: Email address
- phone: Phone number
- linkedin: LinkedIn profile URL
- github: GitHub profile URL
- location: City/location
- university: University/school name
- degree: Degree name
- graduation_year: Expected graduation year
- resume_upload: File upload field for resume/CV (type=file)

TASK:
Map each applicant data key to the CSS selector of the form field it should fill.
Only include mappings where you are confident the field matches.
If a field doesn't exist on the form, omit it from the mapping.
For the resume upload, look for input[type=file] fields.
If the form has a single "name" field (not split into first/last), map it to full_name.
If the form splits name into two fields, map to first_name and last_name instead.

Return ONLY a valid JSON object mapping applicant keys to CSS selectors.
Example: {{"email": "#email-input", "full_name": "input[name=\\"name\\"]", "resume_upload": "#resume-file"}}
"""

    # 1. Try Gemini first
    if gemini_client or gemini_model:
        try:
            print("  [MAP]  Attempting AI mapping with Gemini...")
            if USE_GENAI_SDK and gemini_client:
                response = gemini_client.models.generate_content(
                    model='gemini-2.0-flash',
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                    )
                )
                raw = response.text.strip()
            elif gemini_model:
                response = gemini_model.generate_content(
                    prompt,
                    generation_config=genai_legacy.types.GenerationConfig(
                        response_mime_type="application/json",
                    )
                )
                raw = response.text.strip()
            
            # Clean response
            if "```json" in raw:
                raw = raw.split("```json")[1].split("```")[0].strip()
            elif "```" in raw:
                raw = raw.split("```")[1].split("```")[0].strip()
                
            mapping = json.loads(raw)
            if mapping: return mapping
        except Exception as e:
            print(f"  [!] Gemini mapping failed: {e}")

    # 2. Fallback to Groq
    if groq_client:
        try:
            print("  [MAP]  Falling back to Groq...")
            response = groq_client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
                response_format={"type": "json_object"},
                temperature=0.1,
            )
            raw = response.choices[0].message.content.strip()
            mapping = json.loads(raw)
            return mapping
        except Exception as e:
            print(f"  [!] Groq mapping failed: {e}")

    # 3. Fallback to Cerebras
    cerebras_api_key = os.getenv("CEREBRAS_API_KEY", "").strip()
    if cerebras_api_key:
        try:
            print("  [MAP]  Falling back to Cerebras...")
            url = "https://api.cerebras.ai/v1/chat/completions"
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {cerebras_api_key}"
            }
            payload = {
                "model": "llama3.1-8b",
                "messages": [
                    {"role": "system", "content": "You are an expert at analyzing HTML job application forms. Return ONLY valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0.1
            }
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            data = response.json()
            raw = data['choices'][0]['message']['content'].strip()
            
            # Clean response (just in case)
            if "```json" in raw:
                raw = raw.split("```json")[1].split("```")[0].strip()
            elif "```" in raw:
                raw = raw.split("```")[1].split("```")[0].strip()
                
            mapping = json.loads(raw)
            return mapping
        except Exception as e:
            print(f"  [!] Cerebras mapping failed: {e}")

    return {}


# ── Autofill Engine ──────────────────────────────────────────────────────────
def autofill_form(page, mapping: dict, pdf_path: Path):
    """
    Uses the AI-generated mapping to fill form fields and upload the resume.
    Adds a random human-like delay between each action.
    """
    filled_count = 0

    for key, selector in mapping.items():
        try:
            # Handle resume file upload separately
            if key == "resume_upload":
                abs_pdf = str(pdf_path.resolve())
                print(f"  [UPLOAD] {selector} <- {pdf_path.name}")
                page.set_input_files(selector, abs_pdf)
                human_delay(1.5, 3.0)
                filled_count += 1
                continue

            # Get the value from applicant data
            value = APPLICANT_DATA.get(key)
            if not value:
                continue

            # Check if the element exists on the page
            element = page.query_selector(selector)
            if not element:
                print(f"  [MISS]  Selector not found: {selector}")
                continue

            # Fill text inputs and textareas
            tag = element.evaluate("el => el.tagName.toLowerCase()")
            if tag in ("input", "textarea"):
                print(f"  [FILL]  {selector} <- {key} = \"{value}\"")
                page.fill(selector, value)
                human_delay()
                filled_count += 1
            elif tag == "select":
                print(f"  [SELECT] {selector} <- {key} = \"{value}\"")
                try:
                    page.select_option(selector, label=value)
                except Exception:
                    page.select_option(selector, value=value)
                human_delay()
                filled_count += 1

        except Exception as e:
            print(f"  [ERR]   Failed to fill {key} ({selector}): {e}")

    return filled_count


# ── Database Helpers ──────────────────────────────────────────────────────────
def fetch_ready_jobs(conn: sqlite3.Connection, target_job_id=None) -> list[sqlite3.Row]:
    """Fetch all jobs with RESUME_GENERATED status, or a specific job_id."""
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if target_job_id:
        cursor.execute(
            "SELECT id, title, company_name, apply_url FROM jobs WHERE id = ?",
            (target_job_id,),
        )
    else:
        cursor.execute(
            "SELECT id, title, company_name, apply_url FROM jobs WHERE status = ?",
            (TARGET_STATUS,),
        )
    return cursor.fetchall()


def update_job_status(conn: sqlite3.Connection, job_id: int, new_status: str):
    """Update a job's status in the database."""
    cursor = conn.cursor()
    cursor.execute("UPDATE jobs SET status = ? WHERE id = ?", (new_status, job_id))
    conn.commit()


# ── Main Autofill Dispatcher ─────────────────────────────────────────────────
def run_autofill(target_job_id=None):
    """
    Main loop:
      1. Fetch RESUME_GENERATED jobs from DB.
      2. For each job, launch a headed browser to the apply URL.
      3. Extract form fields -> AI maps them -> autofill + upload resume.
      4. Pause for user to verify and manually click Submit.
      5. Update DB status on confirmation.
    """
    conn = sqlite3.connect(DB_NAME)
    jobs = fetch_ready_jobs(conn, target_job_id=target_job_id)

    if not jobs:
        print()
        print("=" * 56)
        print("  No jobs with status 'RESUME_GENERATED' found.")
        print("  Run previous phases first.")
        print("=" * 56)
        print()
        conn.close()
        return

    total = len(jobs)
    applied_count = 0
    skipped_count = 0

    print()
    print("=" * 56)
    print("  PROJECT ANTIGRAVITY -- PHASE 5: AUTOFILL ENGINE")
    print(f"  {total} job(s) queued for automated application")
    print("-" * 56)
    print("  The browser will open in HEADED mode.")
    print("  Fields will be auto-filled. YOU click Submit.")
    print("=" * 56)
    print()

    with sync_playwright() as p:
        # Launch a visible Chromium browser so the user can watch and verify
        browser = p.chromium.launch(
            headless=False,
            slow_mo=300,  # Slight slowdown so the user can follow along
        )
        context = browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/125.0.0.0 Safari/537.36"
            ),
        )

        for idx, job in enumerate(jobs, start=1):
            db_id = job["id"]
            title = job["title"]
            company = job["company_name"]
            apply_url = job["apply_url"]

            print(f"--- [{idx}/{total}] {title} at {company} ---")

            # 1. Resolve the tailored PDF
            pdf_path = resolve_resume_path(company, title)
            if pdf_path is None:
                print(f"  [!] Resume PDF not found. Skipping.\n")
                skipped_count += 1
                continue

            print(f"  Resume : {pdf_path}")
            print(f"  URL    : {apply_url}")

            # 2. Navigate to the application page
            page = context.new_page()
            try:
                page.goto(apply_url, wait_until="domcontentloaded", timeout=30000)
                human_delay(2.0, 4.0)  # Wait for dynamic content to load
            except PlaywrightTimeout:
                print(f"  [!] Page timed out. Skipping.\n")
                page.close()
                skipped_count += 1
                continue
            except Exception as e:
                print(f"  [!] Navigation error: {e}. Skipping.\n")
                page.close()
                skipped_count += 1
                continue

            # 3. Extract form fields from the page
            print("  [SCAN] Extracting form fields...")
            fields = extract_form_fields(page)

            if not fields:
                print("  [!] No form fields found on page.")
                print("      The application may use an iframe or external portal.")
                print("      Fill manually in the browser, then press Enter.\n")
                user_input = input("  >> Enter when done, 'skip' to skip, 'quit' to exit: ").strip().lower()
                if user_input == "quit":
                    page.close()
                    break
                elif user_input == "skip":
                    skipped_count += 1
                    page.close()
                    continue
                else:
                    update_job_status(conn, db_id, APPLIED_STATUS)
                    applied_count += 1
                    page.close()
                    continue

            print(f"  [SCAN] Found {len(fields)} form field(s). Sending to AI...")

            # 4. AI maps fields to applicant data
            mapping = ai_map_fields(fields)

            if not mapping:
                print("  [!] AI could not map any fields.")
                print("      Fill manually in the browser, then press Enter.\n")
                user_input = input("  >> Enter when done, 'skip' to skip, 'quit' to exit: ").strip().lower()
                if user_input == "quit":
                    page.close()
                    break
                elif user_input == "skip":
                    skipped_count += 1
                    page.close()
                    continue
                else:
                    update_job_status(conn, db_id, APPLIED_STATUS)
                    applied_count += 1
                    page.close()
                    continue

            print(f"  [MAP]  AI mapped {len(mapping)} field(s):")
            for key, sel in mapping.items():
                print(f"         {key:20s} -> {sel}")

            # 5. Autofill the form
            print()
            filled = autofill_form(page, mapping, pdf_path)
            print(f"\n  [DONE] Auto-filled {filled} field(s).")
            print("  >> Verify in the browser, then MANUALLY click Submit.")
            print()

            # 6. Wait for the user to verify and submit
            user_input = input("  >> Press Enter after submitting, 'skip' to skip, 'quit' to exit: ").strip().lower()

            if user_input == "quit":
                print("\n  Exiting autofill engine.\n")
                page.close()
                break
            elif user_input == "skip":
                print(f"  [SKIP] Skipped {title} at {company}.\n")
                skipped_count += 1
            else:
                update_job_status(conn, db_id, APPLIED_STATUS)
                applied_count += 1
                print(f"  [OK]   Marked as APPLIED.\n")

            page.close()

        browser.close()

    # ── Summary ──────────────────────────────────────────────────────────
    conn.close()
    print("=" * 56)
    print(f"  AUTOFILL COMPLETE")
    print(f"  Applied : {applied_count}")
    print(f"  Skipped : {skipped_count}")
    print("=" * 56)
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phase 5: Automated Application Autofill")
    parser.add_argument("--job_id", type=int, help="Target a specific job ID")
    args = parser.parse_args()
    
    run_autofill(target_job_id=args.job_id)
