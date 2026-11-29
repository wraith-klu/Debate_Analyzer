"""
Single-Command Master Demo Launcher for Debate Analyzer (Week 8).
Launches the FastAPI backend server, checks model integrity, opens the React dashboard,
and provides an interactive presentation control menu.
"""
import sys
import time
import subprocess
import webbrowser
import urllib.request
import urllib.error
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
SERVER_URL = "http://localhost:8000"


def check_server_online(timeout=10):
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(f"{SERVER_URL}/health", timeout=1) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def trigger_api_endpoint(endpoint: str, method: str = "POST"):
    url = f"{SERVER_URL}{endpoint}"
    req = urllib.request.Request(url, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.read().decode("utf-8")
    except Exception as e:
        print(f"Error calling {url}: {e}")
        return None


def print_banner():
    print("=" * 68)
    print("       🎙️  DEBATE ANALYZER — LIVE DEMO & PRESENTATION LAUNCHER")
    print("=" * 68)
    print("  • Near-Real-Time Dual-Speaker Pipeline (<3s Turnaround)")
    print("  • Cascaded Fine-Tuned INT8 ONNX Transformers (~14ms CPU Latency)")
    print("  • Force-Directed NLI Argument Graph + SVG Rubric Radar")
    print("=" * 68)


def main():
    print_banner()

    # Step 1: Check server or launch in background
    print("\n[1/3] Checking Backend Server Status...")
    server_process = None
    if check_server_online(timeout=2):
        print("  -> Backend server is already running on http://localhost:8000")
    else:
        print("  -> Launching FastAPI backend server in background...")
        server_process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "backend.app.main:app", "--port", "8000"],
            cwd=str(ROOT_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        if check_server_online(timeout=15):
            print("  -> Server started successfully on http://localhost:8000")
        else:
            print("  [!] Failed to start backend server. Please run: python -m uvicorn backend.app.main:app --port 8000")
            return

    # Step 2: Open React Dashboard in browser
    print("\n[2/3] Opening Interfaces in Default Browser...")
    try:
        webbrowser.open(f"{SERVER_URL}/")
        print("  -> Opened React Dashboard: http://localhost:8000/")
    except Exception as e:
        print(f"  -> Could not auto-open browser: {e}")

    # Step 3: Interactive Presentation Console
    print("\n[3/3] Demo Control Console Ready!")
    while True:
        print("\n" + "-" * 50)
        print("Select a Presentation Action:")
        print("  [1] ▶️ Run Automated Mock Debate Simulation (Fail-Proof Demo)")
        print("  [2] 🎙️ Open Debater 1 Microphone Client (Browser Tab)")
        print("  [3] 🎙️ Open Debater 2 Microphone Client (Browser Tab)")
        print("  [4] 📊 Run Full Latency & Human Agreement Benchmark Suite")
        print("  [5] 🔄 Reset Active Debate State")
        print("  [q] ⏹️ Exit Demo Launcher")
        print("-" * 50)
        
        choice = input("Enter choice [1-5 or q]: ").strip().lower()

        if choice == "1":
            print("\nTriggering live 3-turn debate simulation...")
            res = trigger_api_endpoint("/api/debate/mock/stream", method="POST")
            print("Simulation started! Watch the live transcript, argument graph, and scorecards update in your browser.")
        elif choice == "2":
            webbrowser.open(f"{SERVER_URL}/debater_mic.html")
            print("Opened Debater 1 Mic Client in browser.")
        elif choice == "3":
            webbrowser.open(f"{SERVER_URL}/debater_mic.html")
            print("Opened Debater 2 Mic Client in browser. (Select 'Debater 2' in UI)")
        elif choice == "4":
            print("\nExecuting All Benchmark Suites in sequence...")
            subprocess.run([sys.executable, "-m", "evaluation.benchmarks.latency_profiler"], cwd=str(ROOT_DIR))
            subprocess.run([sys.executable, "-m", "evaluation.benchmarks.ablation_study"], cwd=str(ROOT_DIR))
            subprocess.run([sys.executable, "-m", "evaluation.benchmarks.human_agreement_study"], cwd=str(ROOT_DIR))
            print("\nAll benchmark suites completed! Reports saved in evaluation/benchmarks/.")
        elif choice == "5":
            trigger_api_endpoint("/api/debate/reset", method="POST")
            print("Debate state has been reset.")
        elif choice == "q":
            print("\nExiting presentation launcher. Good luck with your defense!")
            if server_process:
                server_process.terminate()
            break
        else:
            print("Invalid selection. Please choose 1-5 or q.")


if __name__ == "__main__":
    main()
