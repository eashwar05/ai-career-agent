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

RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")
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
    """Fetch jobs from Active Jobs DB"""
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

    headers = {
        "x-rapidapi-host": RAPIDAPI_HOST,
        "x-rapidapi-key": RAPIDAPI_KEY,
        "Content-Type": "application/json"
    }

    print(f"Executing Active Jobs DB API Scan...")
    try:
        response = requests.get(url, headers=headers, params=querystring)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Active Jobs DB API Error: {e}")
        return None

def fetch_jsearch_jobs():
    """Fetch jobs from JSearch API"""
    url = f"https://jsearch.p.rapidapi.com/search"
    
    querystring = {
        "query": "Software Engineer OR AI Engineer OR Data Scientist OR Intern",
        "page": "1",
        "num_pages": "1",
        "country": "in",
        "date_posted": "today",
        "employment_types": "FULLTIME,INTERN"
    }

    headers = {
        "x-rapidapi-host": "jsearch.p.rapidapi.com",
        "x-rapidapi-key": RAPIDAPI_KEY,
    }

    print(f"Executing JSearch API Scan...")
    try:
        response = requests.get(url, headers=headers, params=querystring)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"JSearch API Error: {e}")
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
        
        company = job.get('company', job.get('organization', job.get('employer_name', 'Unknown Company')))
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
                
        description = job.get('description', job.get('job_description', ''))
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
