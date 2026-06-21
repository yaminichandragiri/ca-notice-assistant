import asyncio
import os
from io import BytesIO
from fastapi import UploadFile
from backend.database import SessionLocal
from backend.routers.notices import upload_notice

class MockFile:
    def __init__(self, filename, content):
        self.filename = filename
        self.file = BytesIO(content)

async def test():
    db = SessionLocal()
    try:
        pdf_content = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>\nendobj\n4 0 obj\n<< /Length 21 >>\nstream\nBT /F1 12 Tf 100 700 Td (Hello World) Tj ET\nendstream\nendobj\nxref\n0 5\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n0000000219 00000 n \ntrailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n291\n%%EOF"
        mock_file = MockFile("test.pdf", pdf_content)
        
        # Call the endpoint
        resp = await upload_notice(file=mock_file, db=db)
        print("Success:", resp)
    except Exception as e:
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(test())
