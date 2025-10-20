from flask import Flask, render_template, request, send_file, jsonify
import requests
from bs4 import BeautifulSoup
import io, zipfile
from datetime import datetime

app = Flask(__name__)

URL = "https://newdelhi.dcourts.gov.in/cause-list-%e2%81%84-daily-board/"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/fetch_links')
def fetch_links():
    date = request.args.get('date')
    if not date:
        return jsonify({"error": "Please select a date"}), 400

    formatted_date = datetime.strptime(date, "%Y-%m-%d").strftime("%d %B %Y")
    print(f"Fetching cause list for: {formatted_date}")

    url = "https://newdelhi.dcourts.gov.in/category/cause-list-daily-board/"
    headers = {"User-Agent": "Mozilla/5.0"}
    res = requests.get(url, headers=headers, timeout=15)
    res.raise_for_status()

    soup = BeautifulSoup(res.text, "html.parser")

    # Look for all article or div blocks that might contain PDFs
    candidates = soup.find_all(["article", "div"], class_=lambda x: x in ["post", "entry-content", None])

    links = []
    for block in candidates:
        for a in block.find_all("a", href=True):
            href = a["href"].strip()
            text = a.get_text(strip=True)
            if href.lower().endswith(".pdf"):
                if not href.startswith("http"):
                    href = "https://newdelhi.dcourts.gov.in" + href
                # Optional: filter by month name (like October)
                if formatted_date.split()[1].lower() in text.lower() or formatted_date.split()[1].lower() in href.lower():
                    links.append({"name": text or "Cause List", "url": href})

    # Fallback – if still empty, collect all PDFs on the page
    if not links:
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if href.lower().endswith(".pdf"):
                if not href.startswith("http"):
                    href = "https://newdelhi.dcourts.gov.in" + href
                links.append({"name": a.get_text(strip=True) or "Cause List", "url": href})

    print(f"✅ Found {len(links)} PDF links.")
    return jsonify(links)

@app.route('/download_all')
def download_all():
    date = request.args.get('date')
    if not date:
        return "Missing date", 400

    formatted_date = datetime.strptime(date, "%Y-%m-%d").strftime("%d %B %Y")

    url = "https://newdelhi.dcourts.gov.in/category/cause-list-daily-board/"
    headers = {"User-Agent": "Mozilla/5.0"}
    res = requests.get(url, headers=headers, timeout=15)
    res.raise_for_status()
    soup = BeautifulSoup(res.text, "html.parser")

    # Extract all PDF links with deeper scan
    pdf_links = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        text = a.get_text(strip=True)
        if href.lower().endswith(".pdf"):
            if not href.startswith("http"):
                href = "https://newdelhi.dcourts.gov.in" + href
            if formatted_date.split()[1].lower() in text.lower() or formatted_date.split()[1].lower() in href.lower():
                pdf_links.append({"name": text or "Cause List", "url": href})

    # fallback: all pdfs
    if not pdf_links:
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if href.lower().endswith(".pdf"):
                if not href.startswith("http"):
                    href = "https://newdelhi.dcourts.gov.in" + href
                pdf_links.append({"name": a.get_text(strip=True) or "Cause List", "url": href})

    if not pdf_links:
        return "No PDFs found for that date.", 404

    # Create ZIP
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zf:
        for i, pdf in enumerate(pdf_links, 1):
            try:
                data = requests.get(pdf["url"], headers=headers, timeout=20).content
                safe_name = f"{i:02d}_{pdf['name'].replace('/', '_')[:60]}.pdf"
                zf.writestr(safe_name, data)
                print(f"Added: {safe_name}")
            except Exception as e:
                print("⚠️ Error downloading", pdf["url"], ":", e)

    zip_buffer.seek(0)
    return send_file(
        zip_buffer,
        download_name=f"Delhi_CauseList_{date}.zip",
        as_attachment=True,
        mimetype="application/zip"
    )



    # If no match by date, include all
    if not pdf_links:
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.lower().endswith(".pdf"):
                if not href.startswith("http"):
                    href = "https://newdelhi.dcourts.gov.in" + href
                pdf_links.append({"name": a.get_text(strip=True) or "Cause List", "url": href})

    if not pdf_links:
        return "No PDFs found for that date.", 404

    # Create ZIP in memory
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zf:
        for i, item in enumerate(pdf_links, 1):
            try:
                pdf_data = requests.get(item["url"], timeout=15).content
                safe_name = f"{i:02d}_{item['name'].replace('/', '_')[:50]}.pdf"
                zf.writestr(safe_name, pdf_data)
                print(f"Added: {safe_name}")
            except Exception as e:
                print("⚠️ Error downloading", item["url"], ":", e)

    zip_buffer.seek(0)
    return send_file(
        zip_buffer,
        download_name=f"Delhi_CauseList_{date}.zip",
        as_attachment=True,
        mimetype="application/zip"
    )
