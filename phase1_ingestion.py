"""
Project Antigravity - Phase 1: Job Ingestion Engine
This script fetches active job listings from the Active Jobs DB API via RapidAPI
and stores them into a local SQLite database, ignoring duplicates.
"""

import os
import sqlite3
import requests
from datetime import datetime, timezone
from dotenv import load_dotenv

# 1. Environment Setup
# Load environment variables from the .env file
load_dotenv()

RAPIDAPI_KEYS = [
    os.getenv("RAPIDAPI_KEY"),
    os.getenv("RAPIDAPI_KEY_2"),
    os.getenv("RAPIDAPI_KEY_3")
]
RAPIDAPI_KEYS = [k for k in RAPIDAPI_KEYS if k] # Filter out empty or None
RAPIDAPI_HOST = os.getenv("RAPIDAPI_HOST", "active-jobs-db.p.rapidapi.com")
DB_NAME = "antigravity.db"

# 2. Database Initialization
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id TEXT UNIQUE NOT NULL,
            title TEXT,
            company_name TEXT,
            location TEXT,
            description TEXT,
            apply_url TEXT,
            status TEXT DEFAULT 'pending_review',
            date_added TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()
    print(f"Database initialized: {DB_NAME}")

# 3. API Fetching
def fetch_active_jobs():
    """Fetch jobs from Active Jobs DB (free tier: 25 req/month, 250 jobs/month)"""
    endpoint = "/active-ats-24h"
    url = f"https://{RAPIDAPI_HOST}{endpoint}"
    
    advanced_query = "'Software Engineer' | 'Fullstack Engineer' | 'AI Engineer' | 'Machine Learning Engineer' | 'Data Scientist' | 'Data Analyst' | 'python developer' | 'Software Engineering Intern' | 'Data Science Intern' | 'AI Intern'"
    
    querystring = {
        "offset": "0",
        "limit": "50", 
        "advanced_title_filter": advanced_query,
        "location_filter": "India",
        "description_type": "text",
        "include_ai": "true",
        "ai_experience_level_filter": "0-2"
    }

    for key in RAPIDAPI_KEYS:
        headers = {
            "x-rapidapi-host": RAPIDAPI_HOST,
            "x-rapidapi-key": key,
            "Content-Type": "application/json"
        }

        print(f"Executing Active Jobs DB API Scan with key ending in ...{key[-4:]}...")
        try:
            response = requests.get(url, headers=headers, params=querystring)
            if response.status_code in [429, 403]:
                print(f"   [Active Jobs DB] Rate limit hit or not subscribed (403) for key ...{key[-4:]}, switching to next key...")
                continue
                
            # Log rate limit headers for visibility
            req_remaining = response.headers.get('X-RateLimit-Requests-Remaining', 'N/A')
            req_limit     = response.headers.get('X-RateLimit-Requests-Limit', 'N/A')
            jobs_remaining = response.headers.get('X-RateLimit-Jobs-Remaining', 'N/A')
            jobs_limit     = response.headers.get('X-RateLimit-Jobs-Limit', 'N/A')
            print(f"   [Rate Limits] Requests: {req_remaining}/{req_limit} remaining | Jobs: {jobs_remaining}/{jobs_limit} remaining")
            response.raise_for_status()
            data = response.json()
            count = len(data) if isinstance(data, list) else len(data.get('data', data.get('results', [])))
            print(f"   [Active Jobs DB] Raw records returned: {count}")
            return data
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None and e.response.status_code in [429, 403]:
                print(f"   [Active Jobs DB] Rate limit hit or not subscribed (403) for key ...{key[-4:]}, switching to next key...")
                continue
            print(f"   [Active Jobs DB] API Error: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"   [Active Jobs DB] Response body: {e.response.text[:400]}")
            return None
            
    print("   [Active Jobs DB] All keys exhausted or failed.")
    return None

def fetch_jsearch_jobs():
    """Fetch jobs from JSearch API"""
    url = f"https://jsearch.p.rapidapi.com/search"
    
    querystring = {
        "query": "Software Engineer OR AI Engineer OR Data Scientist OR Intern India",
        "page": "1",
        "num_pages": "1",
        "country": "in",
        "date_posted": "today",
        "employment_types": "FULLTIME,INTERN"
    }

    for key in RAPIDAPI_KEYS:
        headers = {
            "x-rapidapi-host": "jsearch.p.rapidapi.com",
            "x-rapidapi-key": key,
        }

        print(f"Executing JSearch API Scan with key ending in ...{key[-4:]}...")
        try:
            response = requests.get(url, headers=headers, params=querystring)
            if response.status_code in [429, 403]:
                print(f"   [JSearch] Rate limit hit or not subscribed (403) for key ...{key[-4:]}, switching to next key...")
                continue
            response.raise_for_status()
            data = response.json()
            count = len(data.get('data', [])) if isinstance(data, dict) else len(data)
            print(f"   [JSearch] Raw records returned: {count}")
            return data
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None and e.response.status_code in [429, 403]:
                print(f"   [JSearch] Rate limit hit or not subscribed (403) for key ...{key[-4:]}, switching to next key...")
                continue
            print(f"   [JSearch] API Error: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"   [JSearch] Response body: {e.response.text[:400]}")
            return None
            
    print("   [JSearch] All keys exhausted or failed.")
    return None

# 4. Data Parsing & Storage
def ingest_jobs(api_data):
    if not api_data:
        print("No data to ingest.")
        return

    jobs_list = []
    if isinstance(api_data, list):
        jobs_list = api_data
    elif isinstance(api_data, dict):
        jobs_list = api_data.get('data', api_data.get('results', []))
        
    if not jobs_list:
        print("No job records found in this batch.")
        return

    fetched_count = len(jobs_list)
    saved_count = 0
    duplicates_count = 0

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    for job in jobs_list:
        # Standardized schema fallback mapping seamlessly capturing 
        # both Active Jobs DB formats and JSearch formats
        job_id = str(job.get('id', job.get('job_id', '')))
        title = job.get('title', job.get('job_title', 'Unknown Title'))
        
        # Active Jobs DB uses 'organization' (string or dict); JSearch uses 'employer_name'
        company = job.get('organization', job.get('company', job.get('employer_name', 'Unknown Company')))
        if isinstance(company, dict):
            company_name = company.get('name', 'Unknown Company')
        else:
            company_name = company
            
        loc = job.get('location', 'Unknown Location')
        if loc == 'Unknown Location' and job.get('locations_derived'):
            loc = job.get('locations_derived')[0]
        # JSearch specific location mapping
        if loc == 'Unknown Location' and 'job_city' in job:
            loc = f"{job.get('job_city', '')}, {job.get('job_state', '')}, {job.get('job_country', '')}".strip(', ')
                
        # Active Jobs DB uses 'description_text'; JSearch uses 'job_description'
        description = job.get('description_text', job.get('description', job.get('job_description', '')))
        apply_url = job.get('url', job.get('apply_url', job.get('job_apply_link', '')))

        if not job_id:
            continue

        try:
            cursor.execute('''
                INSERT INTO jobs (job_id, title, company_name, location, description, apply_url)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (job_id, title, company_name, loc, description, apply_url))
            saved_count += 1
            
        except sqlite3.IntegrityError:
            duplicates_count += 1

    conn.commit()
    conn.close()

    print(f" -> Fetched: {fetched_count} | Saved: {saved_count} | Duplicates: {duplicates_count}")

if __name__ == "__main__":
    init_db()
    
    print("\n" + "="*40)
    print(" PIPELINE BATCH INGESTION STARTING")
    print("="*40)
    
    # Execute the Antigravity DB framework
    data_1 = fetch_active_jobs()
    if data_1:
        ingest_jobs(data_1)
        
    # Execute the JSearch framework
    data_2 = fetch_jsearch_jobs()
    if data_2:
        ingest_jobs(data_2)
        
    print("="*40 + "\n")
