
import subprocess
import sys
import os
import time
import signal

def run_services():
    root_dir = os.getcwd()
    
    # 1. Start Backend
    print("[SYSTEM] Starting Backend (FastAPI on port 8001)...")
    backend_proc = subprocess.Popen(
        [sys.executable, "-m", "backend.main"],
        cwd=root_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    
    # 2. Start Frontend
    print("[SYSTEM] Starting Frontend (Vite)...")
    frontend_dir = os.path.join(root_dir, "frontend")
    frontend_proc = subprocess.Popen(
        ["npm.cmd", "run", "dev"],
        cwd=frontend_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    
    def signal_handler(sig, frame):
        print("\n[SYSTEM] Shutting down services...")
        backend_proc.terminate()
        frontend_proc.terminate()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    
    print("\n" + "="*50)
    print("Medical Agentic RAG is starting up!")
    print("Backend: http://localhost:8001")
    print("Frontend: Check Vite output for URL (usually http://localhost:5173)")
    print("Press Ctrl+C to stop both services.")
    print("="*50 + "\n")

    import threading
    
    def stream_output(proc, prefix):
        for line in iter(proc.stdout.readline, ''):
            if line:
                print(f"{prefix} {line.strip()}")
            if proc.poll() is not None:
                break

    # Start threads for output streaming
    backend_thread = threading.Thread(target=stream_output, args=(backend_proc, "[BACKEND]"), daemon=True)
    frontend_thread = threading.Thread(target=stream_output, args=(frontend_proc, "[FRONTEND]"), daemon=True)
    
    backend_thread.start()
    frontend_thread.start()

    try:
        while True:
            # Check if processes are still running
            if backend_proc.poll() is not None:
                print(f"[ERROR] Backend stopped with code {backend_proc.returncode}")
                break
            if frontend_proc.poll() is not None:
                print(f"[ERROR] Frontend stopped with code {frontend_proc.returncode}")
                break
            time.sleep(1)
            
    except KeyboardInterrupt:
        signal_handler(None, None)

if __name__ == "__main__":
    # Ensure dependencies are installed for backend at least
    # (Assuming user has run pip install -r requirements.txt)
    
    try:
        run_services()
    except Exception as e:
        print(f"[CRITICAL] Failed to start services: {e}")
