import os
import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
from api.main import app

client = TestClient(app)

def generate_pdf(path: str, text_lines: list):
    """Utility to generate a real PDF file with specific text lines for testing."""
    c = canvas.Canvas(path)
    y = 750
    for line in text_lines:
        c.drawString(100, y, line)
        y -= 30
    c.save()

@pytest.fixture(scope="module")
def mock_pdfs():
    # Setup paths
    os.makedirs("data/test_docs", exist_ok=True)
    annual_pdf_path = "data/test_docs/tcs_annual_report.pdf"
    concall_pdf_path = "data/test_docs/tcs_concall.pdf"
    
    # 1. Create mock annual report PDF
    annual_text = [
        "TCS Annual Report FY25 - Financial Highlights",
        "In the FY25 annual report, TCS reported operating margins of 26.5% due to operational efficiencies.",
        "Revenue increased by 10% YoY, driven by solid demand in the Cloud and AI service divisions.",
        "Promoters retained their 72% stake showing strong long-term commitment."
    ]
    generate_pdf(annual_pdf_path, annual_text)
    
    # 2. Create mock concall PDF
    concall_text = [
        "TCS Q3 Concall Transcript - Management Commentary",
        "During the Q3 concall, the CEO explained that margins were under pressure due to employee wage hikes.",
        "However, management highlighted that pricing renegotiations will offset this pressure in Q4.",
        "The deal pipeline remained robust at 8.1 billion USD with strong traction in EMEA."
    ]
    generate_pdf(concall_pdf_path, concall_text)
    
    yield annual_pdf_path, concall_pdf_path
    
    # Clean up files after test
    for path in (annual_pdf_path, concall_pdf_path):
        if os.path.exists(path):
            os.remove(path)

def test_filings_ingestion_and_ask(mock_pdfs):
    annual_path, concall_path = mock_pdfs
    symbol = "TCS"
    
    # Clean any existing indexed embeddings directory to prevent pollution
    symbol_dir = os.path.join("data", "embeddings", symbol)
    if os.path.exists(symbol_dir):
        import shutil
        shutil.rmtree(symbol_dir)
        
    # 1. Ingest Annual Report
    with open(annual_path, "rb") as f:
        response = client.post(
            f"/filings/{symbol}/ingest",
            files={"file": (os.path.basename(annual_path), f, "application/pdf")},
            data={"doc_type": "Annual Report FY25"}
        )
    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert response.json()["chunks_added"] > 0
    
    # 2. Ingest Concall Transcript
    with open(concall_path, "rb") as f:
        response = client.post(
            f"/filings/{symbol}/ingest",
            files={"file": (os.path.basename(concall_path), f, "application/pdf")},
            data={"doc_type": "Concall Q3 Transcript"}
        )
    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert response.json()["chunks_added"] > 0
    
    # 3. Ask Question 1: Margins from Annual Report
    response = client.post(
        f"/filings/{symbol}/ask",
        json={"question": "what was the operating margin reported in the annual report?"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "26.5%" in data["answer"]
    # Verify citations
    assert len(data["citations"]) > 0
    assert any("Annual Report FY25" in c["source"] for c in data["citations"])
    
    # 4. Ask Question 2: Margin pressure from Q3 concall
    response = client.post(
        f"/filings/{symbol}/ask",
        json={"question": "why were margins under pressure during the Q3 concall?"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "wage hikes" in data["answer"].lower() or "employee" in data["answer"].lower()
    # Verify citations
    assert len(data["citations"]) > 0
    assert any("Concall Q3 Transcript" in c["source"] for c in data["citations"])
    
    # 5. Ask Question 3: Pricing renegotiations
    response = client.post(
        f"/filings/{symbol}/ask",
        json={"question": "what did management say about pricing renegotiations?"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "pricing" in data["answer"].lower() or "offset" in data["answer"].lower()
    # Verify citations
    assert len(data["citations"]) > 0
    assert any("Concall Q3 Transcript" in c["source"] for c in data["citations"])
