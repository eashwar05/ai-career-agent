import os
import sqlite3
import asyncio
import subprocess
import re
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
from collections import defaultdict

app = FastAPI(title="Project Antigravity Command Center")

# Mount resumes for downloading
RESUME_DIR = os.path.join(os.getenv("DISK_PATH", "."), "resumes")
if os.path.exists(RESUME_DIR):
    app.mount("/resumes", StaticFiles(directory=RESUME_DIR), name="resumes")

# Enable CORS for React development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_NAME = os.path.join(os.getenv("DISK_PATH", "."), "antigravity.db")
RESUME_DIR = os.path.join(os.getenv("DISK_PATH", "."), "resumes")

# Ensure resume directory exists
if not os.path.exists(RESUME_DIR):
    os.makedirs(RESUME_DIR, exist_ok=True)

# ── Data Models ──────────────────────────────────────────────────────────────
class Job(BaseModel):
    id: int
    job_id: str
    title: Optional[str]
    company_name: Optional[str]
    location: Optional[str]
    status: str
    score: Optional[int]
    reason: Optional[str]
    date_added: str

class JobUpdate(BaseModel):
    status: Optional[str]
    score: Optional[int]

# ── Database Helpers ──────────────────────────────────────────────────────────
def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

# ── Endpoints ────────────────────────────────────────────────────────────────
@app.get("/api/jobs")
async def get_jobs():
    conn = get_db_connection()
    jobs = conn.execute("SELECT * FROM jobs ORDER BY date_added DESC").fetchall()
    conn.close()
    
    result = []
    for job in jobs:
        j = dict(job)
        # Replicate Phase 3 sterilization logic for resume filenames
        if j['company_name'] and j['title']:
            safe_company = re.sub(r'[\\/*?:"<>|]', "", j['company_name']).replace(" ", "_")
            safe_title = re.sub(r'[\\/*?:"<>|]', "", j['title']).replace(" ", "_")
            filename = f"Resume_{safe_company}_{safe_title}.pdf"
            # In production, we assume the resume serves via the /resumes static mount
            j['resume_url'] = f"/resumes/{filename}"
        else:
            j['resume_url'] = None
        result.append(j)
        
    return result

@app.put("/api/jobs/{id}")
async def update_job(id: int, update: JobUpdate):
    conn = get_db_connection()
    if update.status:
        conn.execute("UPDATE jobs SET status = ? WHERE id = ?", (update.status, id))
    if update.score is not None:
        conn.execute("UPDATE jobs SET score = ? WHERE id = ?", (update.score, id))
    conn.commit()
    conn.close()
    return {"status": "success"}

@app.delete("/api/jobs/{id}")
async def delete_job(id: int):
    conn = get_db_connection()
    conn.execute("DELETE FROM jobs WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"status": "success"}

@app.get("/api/analytics")
async def get_analytics():
    conn = get_db_connection()
    
    # Success Rate (Applied vs Response)
    total_applied = conn.execute("SELECT COUNT(*) FROM jobs WHERE status = 'APPLIED'").fetchone()[0]
    # For now, we assume 'INTERVIEW' is the response status
    total_interviews = conn.execute("SELECT COUNT(*) FROM jobs WHERE status = 'INTERVIEW'").fetchone()[0]
    
    # Funnel Data
    funnel = {
        "ingested": conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],
        "tailored": conn.execute("SELECT COUNT(*) FROM jobs WHERE status = 'RESUME_GENERATED'").fetchone()[0],
        "applied": total_applied,
        "interviews": total_interviews
    }
    
    # Skill Heatmap (Basic extraction from descriptions)
    descriptions = conn.execute("SELECT description FROM jobs WHERE description IS NOT NULL").fetchall()
    keywords = ["python", "react", "fastapi", "aws", "docker", "kubernetes", "sql", "typescript", "javascript", "machine learning", "ai"]
    heatmap = defaultdict(int)
    for row in descriptions:
        desc = row['description'].lower()
        for kw in keywords:
            if kw in desc:
                heatmap[kw] += 1
                
    # Sort heatmap and take top 10
    sorted_heatmap = dict(sorted(heatmap.items(), key=lambda item: item[1], reverse=True)[:10])
    
    conn.close()
    return {
        "funnel": funnel,
        "skills": sorted_heatmap,
        "success_rate": (total_interviews / total_applied * 100) if total_applied > 0 else 0
    }

# ── Execution & Log Streaming ────────────────────────────────────────────────

# Store logs per job/phase in memory for streaming
process_logs = defaultdict(list)
active_processes = {}

@app.post("/api/run/{phase}")
@app.post("/api/run/{phase}/{job_id}")
async def run_phase(phase: str, job_id: Optional[int] = None):
    script_map = {
        "1": "phase1_ingestion.py",
        "2": "phase2_evaluator.py",
        "3": "phase3_tailor.py",
        "5": "phase5_autofill.py",
        "6": "phase6_prep.py"
    }
    
    if phase not in script_map:
        raise HTTPException(status_code=404, detail="Phase not found")
        
    script_name = script_map[phase]
    cmd = ["python", script_name]
    if job_id:
        cmd.extend(["--job_id", str(job_id)])
        
    process_id = f"{phase}_{job_id}" if job_id else phase
    
    # Clear previous logs
    process_logs[process_id] = []
    
    async def run_process():
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT
        )
        
        while True:
            line = await process.stdout.readline()
            if not line:
                break
            log_line = line.decode('utf-8').strip()
            process_logs[process_id].append(log_line)
            # Limit log size
            if len(process_logs[process_id]) > 500:
                process_logs[process_id].pop(0)
        
        await process.wait()
        process_logs[process_id].append(f"--- Process Finished with exit code {process.returncode} ---")

    asyncio.create_task(run_process())
    return {"status": "started", "process_id": process_id}

@app.get("/api/stream/{process_id}")
async def stream_logs(process_id: str, request: Request):
    async def event_generator():
        last_idx = 0
        while True:
            if await request.is_disconnected():
                break
            
            # If buffer was reset (shorter than last_idx), reset search
            if last_idx > len(process_logs[process_id]):
                last_idx = 0

            if last_idx < len(process_logs[process_id]):
                for i in range(last_idx, len(process_logs[process_id])):
                    yield {
                        "event": "log",
                        "data": process_logs[process_id][i]
                    }
                last_idx = len(process_logs[process_id])
            
            # Check if process finished (marker in logs)
            if process_logs[process_id] and "--- Process Finished" in process_logs[process_id][-1]:
                # Send one last check and then potentially end or just wait
                pass

            await asyncio.sleep(0.5)

    return EventSourceResponse(event_generator())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
