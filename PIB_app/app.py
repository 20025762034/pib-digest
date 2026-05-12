from flask import Flask, render_template, request, jsonify
import requests
from bs4 import BeautifulSoup
import datetime
import re
import time

app = Flask(__name__)

# ---------- CONFIG ----------
DAILY_URL = "https://www.pib.gov.in/allRel.aspx?reg=3&lang=1"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
}

UPSC_KEYWORDS = [
    # Paste your full keyword list here (the same one we used before)
    # I'm putting a short version for space, but please copy your complete list
    "parliament", "supreme court", "election", "constitution", "bill", "act",
    "president", "governor", "amendment", "fundamental rights", "dpsp",
    "judiciary", "tribunal", "federalism", "local government", "panchayati raj",
    "prime minister", "cabinet", "approves", "launch", "scheme",
    "gdp", "inflation", "budget", "fiscal", "rbi", "monetary policy", "exports",
    "import", "msme", "startup", "unemployment", "poverty", "economic survey",
    "banking", "insurance", "tax", "gst", "disinvestment",
    "climate change", "biodiversity", "pollution", "conservation", "wildlife",
    "forest", "river", "monsoon", "earthquake", "disaster", "renewable energy",
    "wetland", "ramsar", "carbon", "paris agreement",
    "isro", "nasa", "satellite", "mission", "ai ", "artificial intelligence",
    "5g", "digital india", "cyber", "biotech", "vaccine", "health", "disease",
    "united nations", "who", "imf", "world bank", "g20", "bilateral", "summit",
    "neighbourhood", "saarc", "bimstec", "foreign policy", "diaspora",
    "caste", "gender", "tribe", "education", "migration", "urban",
    "rural", "inequality", "social justice", "empowerment",
    "committee", "commission", "report", "index", "portal", "yojana"
]

# ---------- HELPERS ----------
def clean_text(text):
    text = re.sub(r'<.*?>', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def extract_article_content(pr_url):
    try:
        resp = requests.get(pr_url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        content_div = None
        for sel in ["div#Releseases", "div.press-content", "div.content-area", "div.col-xs-12"]:
            content_div = soup.select_one(sel)
            if content_div:
                break
        if not content_div:
            content_div = soup.body
        for script in content_div(["script", "style"]):
            script.decompose()
        text = clean_text(content_div.get_text())
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        filtered = [line for line in lines if len(line) > 30 or re.search(r'[A-Z][a-z]{3,}', line)]
        text = ' '.join(filtered)
        words = text.split()
        summary = ' '.join(words[:800])
        if len(words) > 800:
            summary += '... [truncated]'
        return summary
    except:
        return None

def fetch_today_releases():
    try:
        resp = requests.get(DAILY_URL, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        html = resp.text
    except:
        return []

    soup = BeautifulSoup(html, "html.parser")
    releases = []
    for link in soup.find_all("a", href=re.compile(r"PressRelease(Page|Iframe)")):
        title = link.get_text(strip=True)
        href = link["href"]
        full_url = "https://www.pib.gov.in" + href if href.startswith("/") else href
        if title and full_url:
            releases.append({"title": title, "link": full_url})

    seen = set()
    unique = []
    for r in releases:
        if r["title"] not in seen:
            seen.add(r["title"])
            unique.append(r)

    relevant = [r for r in unique if any(kw in r["title"].lower() for kw in UPSC_KEYWORDS)]
    return relevant

# ---------- ROUTES ----------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/fetch')
def fetch():
    today = datetime.date.today().strftime("%d %B %Y")
    releases = fetch_today_releases()
    digest = []
    for i, rel in enumerate(releases):
        print(f"Fetching {i+1}/{len(releases)}: {rel['title'][:60]}")
        summary = extract_article_content(rel["link"])
        digest.append({
            "title": rel["title"],
            "link": rel["link"],
            "summary": summary or "Summary not available."
        })
        time.sleep(0.5)
    return jsonify({"date": today, "articles": digest})

if __name__ == "__main__":
    app.run(debug=True)