"""
Project Antigravity - Phase 5: The Dispatcher (Semi-Automated Application Concierge)
This script fetches jobs marked 'READY_FOR_OUTREACH' from the database, opens
the application page and tailored resume side-by-side, and waits for the user
to manually submit each application before marking it as 'APPLIED'.

Tech Stack: sqlite3, webbrowser, os, platform, subprocess, pathlib
"""

import os
import re
import sys
import sqlite3
import argparse
import platform
import subprocess
import webbrowser
from pathlib import Path
from datetime import datetime

# Force UTF-8 output on Windows to handle special characters
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

# ── Configuration ────────────────────────────────────────────────────────────
DB_NAME = "antigravity.db"
RESUME_DIR = Path("resumes")
TARGET_STATUS = "RESUME_GENERATED"
APPLIED_STATUS = "APPLIED"


# ── Cross-Platform PDF Opener ────────────────────────────────────────────────
def open_pdf(pdf_path: Path):
    """
    Opens a PDF file in the system's default viewer using the appropriate
    method for each operating system.

    - Windows:  os.startfile() — a native Win32 shell call.
    - macOS:    subprocess.run(['open', ...]) — delegates to macOS Finder.
    - Linux:    subprocess.run(['xdg-open', ...]) — uses the freedesktop
                standard MIME handler.
    """
    system = platform.system()

    if system == "Windows":
        os.startfile(str(pdf_path))
    elif system == "Darwin":  # macOS
        subprocess.run(["open", str(pdf_path)], check=True)
    else:  # Linux / other POSIX
        subprocess.run(["xdg-open", str(pdf_path)], check=True)


# ── Resume Path Resolver ─────────────────────────────────────────────────────
def resolve_resume_path(company_name: str, title: str) -> Path | None:
    """
    Resolves the tailored resume PDF path using the Phase 3 naming convention:
        Resume_{SafeCompany}_{SafeTitle}.pdf

    Special characters are stripped; spaces become underscores.
    Returns None if the file does not exist on disk.
    """
    safe_company = re.sub(r'[\\/*?:"<>|]', "", company_name).replace(" ", "_")
    safe_title = re.sub(r'[\\/*?:"<>|]', "", title).replace(" ", "_")
    pdf_name = f"Resume_{safe_company}_{safe_title}.pdf"
    pdf_path = RESUME_DIR / pdf_name

    if pdf_path.exists():
        return pdf_path

    # Fallback: try a simpler naming scheme (Resume_Eashwar_{Company}.pdf)
    # in case the convention was changed between phases.
    fallback_name = f"Resume_Eashwar_{safe_company}.pdf"
    fallback_path = RESUME_DIR / fallback_name
    if fallback_path.exists():
        return fallback_path

    return None


# ── Database Helpers ──────────────────────────────────────────────────────────
def fetch_ready_jobs(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Fetch all jobs marked as READY_FOR_OUTREACH."""
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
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


# ── Dispatcher Core ──────────────────────────────────────────────────────────
def dispatch(no_resume: bool = False):
    """
    Main dispatcher loop:
      1. Query RESUME_GENERATED jobs.
      2. For each job, locate the resume PDF (unless --no-resume) and open
         it + the apply URL.
      3. Wait for user input — Enter marks 'APPLIED', 'skip' moves on.

    Args:
        no_resume: When True, skip the PDF lookup/launch and open only the
                   apply URL. Useful for applying with your base resume.
    """
    conn = sqlite3.connect(DB_NAME)
    jobs = fetch_ready_jobs(conn)

    if not jobs:
        print()
        print("=" * 50)
        print("  No jobs with status 'RESUME_GENERATED'.")
        print("  Run previous phases first or update status.")
        print("=" * 50)
        print()
        conn.close()
        return

    total = len(jobs)
    applied_count = 0
    skipped_count = 0

    print()
    print("=" * 52)
    print("  PROJECT ANTIGRAVITY -- PHASE 5: DISPATCHER")
    if no_resume:
        print("  ⚠  MODE: No-Resume Bypass (base resume only)")
    print(f"  {total} job(s) queued for outreach")
    print("-" * 52)
    print("  Enter  -> mark as APPLIED")
    print("  skip   -> skip without updating")
    print("  quit   -> exit dispatcher")
    print("=" * 52)
    print()

    for idx, job in enumerate(jobs, start=1):
        db_id = job["id"]
        title = job["title"]
        company = job["company_name"]
        apply_url = job["apply_url"]

        print(f"--- [{idx}/{total}] NOW APPLYING: {title} at {company} ---")

        if no_resume:
            # ── No-Resume Mode: skip PDF entirely ────────────────────────
            print(f"  Resume : [skipped — using base resume]")
            print(f"  Apply  : {apply_url}")
        else:
            # ── Normal Mode: resolve tailored PDF ────────────────────────
            pdf_path = resolve_resume_path(company, title)

            if pdf_path is None:
                print(f"  [!] Resume PDF not found for '{company} - {title}'.")
                print(f"      Expected in: {RESUME_DIR}/")
                print(f"      Tip: run with --no-resume to skip this check.")
                print(f"      Skipping this job.\n")
                skipped_count += 1
                continue

            print(f"  Resume : {pdf_path}")
            print(f"  Apply  : {apply_url}")

            try:
                open_pdf(pdf_path)
            except Exception as e:
                print(f"  [!] Could not open PDF viewer: {e}")

        # Open the apply URL in both modes
        try:
            webbrowser.open(apply_url)
        except Exception as e:
            print(f"  [!] Could not open browser: {e}")

        # Wait for user action
        print()
        user_input = input("  >> Press Enter when submitted, 'skip' to skip, 'quit' to exit: ").strip().lower()

        if user_input == "quit":
            print("\n  Exiting dispatcher early.\n")
            break
        elif user_input == "skip":
            print(f"  [SKIP] Skipped {title} at {company}.\n")
            skipped_count += 1
        else:
            update_job_status(conn, db_id, APPLIED_STATUS)
            applied_count += 1
            print(f"  [OK] Marked as APPLIED.\n")

    # ── Summary ──────────────────────────────────────────────────────────
    conn.close()
    print("\u2550" * 52)
    print(f"  DISPATCH COMPLETE \u2014 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"  Applied : {applied_count}")
    print(f"  Skipped : {skipped_count}")
    print("\u2550" * 52)
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Phase 5 Dispatcher — semi-automated application concierge."
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Skip the tailored PDF check and launch. Apply with your base resume.",
    )
    args = parser.parse_args()
    dispatch(no_resume=args.no_resume)
