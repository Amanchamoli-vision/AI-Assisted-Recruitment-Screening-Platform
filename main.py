# main.py — AI HR Recruitment & Screening Engine Entrypoint
import sys
import os

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from app.background.ingestion_worker import IngestionWorker

def main():
    worker = IngestionWorker()
    try:
        worker.run()
    except KeyboardInterrupt:
        print("\n\n🛑 Ingestion Engine stopped by user.")

if __name__ == "__main__":
    main()
