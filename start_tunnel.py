# start_tunnel.py — Fast Cloudflare HTTP/2 Tunnel for Streamlit Dashboard
import os
import sys
import time
import subprocess
import re

CLOUDFLARED_EXE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloudflared.exe")

def main():
    print("=" * 65)
    print("🌐 SRHU Screening Platform — High-Speed Public Tunnel")
    print("=" * 65)

    if not os.path.exists(CLOUDFLARED_EXE):
        print(f"❌ cloudflared.exe not found at: {CLOUDFLARED_EXE}")
        return

    # Auto-detect which port Streamlit is active on (8501 or 8502)
    import socket
    port = 8501
    for p in [8501, 8502]:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.5)
                if s.connect_ex(('127.0.0.1', p)) == 0:
                    port = p
                    break
        except Exception:
            pass

    print(f"\n🚀 Detected active Streamlit on port {port}. Starting HTTP/2 Tunnel...")

    cmd = [CLOUDFLARED_EXE, "tunnel", "--protocol", "http2", "--url", f"http://localhost:{port}"]

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    public_url = None
    url_pattern = re.compile(r'https://[a-zA-Z0-9\-]+\.trycloudflare\.com')

    try:
        for line in iter(proc.stdout.readline, ''):
            match = url_pattern.search(line)
            if match:
                public_url = match.group(0)
                print("\n" + "═" * 65)
                print(f"🎉 LIVE FAST PUBLIC URL :  {public_url}")
                print("═" * 65)
                print("\n👉 Share this URL with anyone on any device!")
                print("👉 Press Ctrl+C anytime to stop the tunnel.\n")
                break

        # Keep running
        proc.wait()
    except KeyboardInterrupt:
        print("\n🛑 Stopping tunnel...")
        proc.terminate()
        proc.wait()
        print("✅ Tunnel closed.")

if __name__ == "__main__":
    main()
