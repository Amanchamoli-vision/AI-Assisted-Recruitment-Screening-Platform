# run_all.py — Enterprise Unified Launcher for SRHU AI Recruitment Platform
# Concurrently launches:
#  1. FastAPI Enterprise REST API (Port 8000)
#  2. Streamlit Modern SaaS Dashboard (Port 8501)
#  3. Background Ingestion Engine (main.py)

import os
import sys
import subprocess
import time
import signal
import atexit

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(PROJECT_DIR)

# Locate Python and Streamlit inside .venv
VENV_PYTHON = os.path.join(PROJECT_DIR, ".venv", "Scripts", "python.exe")
VENV_STREAMLIT = os.path.join(PROJECT_DIR, ".venv", "Scripts", "streamlit.exe")

PYTHON_EXEC = VENV_PYTHON if os.path.exists(VENV_PYTHON) else sys.executable
STREAMLIT_EXEC = VENV_STREAMLIT if os.path.exists(VENV_STREAMLIT) else None

processes = []

def cleanup():
    """Terminate all spawned processes cleanly on exit."""
    print("\n🛑 Shutting down all SRHU platform services...")
    for proc in processes:
        if proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
    print("✅ All services stopped safely.")

atexit.register(cleanup)

def signal_handler(sig, frame):
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
if hasattr(signal, "SIGTERM"):
    signal.signal(signal.SIGTERM, signal_handler)

def main():
    print("=" * 70)
    print("🚀 SRHU AI RECRUITMENT & SCREENING PLATFORM (ENTERPRISE EDITION)")
    print("=" * 70)
    print(f"📂 Project Directory : {PROJECT_DIR}")
    print(f"🐍 Python Executable  : {PYTHON_EXEC}")
    print("=" * 70)

    # 1. Start FastAPI REST API Server (Port 8000)
    print("\n[1/3] ⚙️  Starting FastAPI REST Backend (server.py on port 8000)...")
    api_cmd = [PYTHON_EXEC, "-m", "uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]
    api_proc = subprocess.Popen(api_cmd, cwd=PROJECT_DIR)
    processes.append(api_proc)

    time.sleep(2)

    # 2. Start Background Email Ingestion Daemon
    print("[2/3] 📬 Starting Email Ingestion Daemon (main.py)...")
    backend_cmd = [PYTHON_EXEC, "main.py"]
    backend_proc = subprocess.Popen(backend_cmd, cwd=PROJECT_DIR)
    processes.append(backend_proc)

    time.sleep(1)

    # 3. Start Modern SaaS Streamlit Frontend (Port 8501)
    print("[3/3] 🌐 Starting Modern Streamlit Dashboard (dashboard.py on port 8501)...")
    if STREAMLIT_EXEC and os.path.exists(STREAMLIT_EXEC):
        frontend_cmd = [STREAMLIT_EXEC, "run", "dashboard.py"]
    else:
        frontend_cmd = [PYTHON_EXEC, "-m", "streamlit", "run", "dashboard.py"]

    frontend_proc = subprocess.Popen(frontend_cmd, cwd=PROJECT_DIR)
    processes.append(frontend_proc)

    print("\n" + "=" * 70)
    print("✨ PLATFORM SERVICES SUCCESSFULLY LAUNCHED!")
    print("   🌐 Interactive Web UI : http://localhost:8501")
    print("   📄 REST API & Swagger : http://localhost:8000/docs")
    print("   🩺 System Health Check : http://localhost:8000/api/v1/system/health")
    print("=" * 70)
    print("👉 Press Ctrl+C in this terminal window to stop all services gracefully.")
    print("=" * 70 + "\n")

    # Keep alive loop
    while True:
        time.sleep(1)
        # If frontend or backend died, check status
        if frontend_proc.poll() is not None and api_proc.poll() is not None:
            print("All core processes have exited.")
            break

if __name__ == "__main__":
    main()
