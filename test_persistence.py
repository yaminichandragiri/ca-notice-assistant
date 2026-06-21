import requests
import os
import time
import subprocess
import sys

# Create dummy PDF
with open("dummy.pdf", "wb") as f:
    f.write(b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>\nendobj\n4 0 obj\n<< /Length 21 >>\nstream\nBT /F1 12 Tf 100 700 Td (Hello World) Tj ET\nendstream\nendobj\nxref\n0 5\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n0000000219 00000 n \ntrailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n291\n%%EOF")

def test_persistence():
    print("Starting backend server...")
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app", "--port", "8000"], cwd=r"c:\Users\YAMINI\Desktop\CA_Assistant\ca-notice")
    time.sleep(3) # Wait for server to start
    
    try:
        print("Uploading dummy PDF...")
        with open("dummy.pdf", "rb") as f:
            for _ in range(10):
                try:
                    resp = requests.post("http://127.0.0.1:8000/api/notices/upload", files={"file": f})
                    break
                except requests.exceptions.ConnectionError:
                    time.sleep(1)
            else:
                print("Server did not start")
                return
        
        if resp.status_code != 201:
            print("Upload failed:", resp.text)
            return
            
        data = resp.json()
        notice_id = data["id"]
        print("Uploaded successfully. Notice ID:", notice_id)
        
        print("Killing server...")
        server.terminate()
        server.wait()
        
        print("Restarting server...")
        server2 = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app", "--port", "8000"], cwd=r"c:\Users\YAMINI\Desktop\CA_Assistant\ca-notice")
        time.sleep(3)
        
        try:
            print("Fetching notice list...")
            for _ in range(10):
                try:
                    resp = requests.get("http://127.0.0.1:8000/api/notices/")
                    break
                except requests.exceptions.ConnectionError:
                    time.sleep(1)
            else:
                print("Server 2 did not start")
                return
            notices = resp.json()
            found = any(n["id"] == notice_id for n in notices)
            print("Notice persisted across restarts:", found)
        finally:
            server2.terminate()
            server2.wait()
            
    finally:
        if server.poll() is None:
            server.terminate()

if __name__ == "__main__":
    test_persistence()
