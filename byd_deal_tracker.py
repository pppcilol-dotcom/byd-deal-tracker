import smtplib, ssl, os, datetime, urllib.request, urllib.parse, re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

TO_EMAIL = "pppcilol@gmail.com"
FROM_EMAIL = "pppcilol@gmail.com"
GMAIL_APP_PW = os.environ.get("GMAIL_APP_PASSWORD", "")

def google_search(query, num=4):
    results = []
    try:
        encoded = urllib.parse.quote_plus(query)
        url = f"https://www.google.com/search?q={encoded}&num={num}&gl=au&hl=en"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            html = r.read().decode("utf-8", errors="ignore")
        titles = re.findall(r'<h3[^>]*>(.*?)</h3>', html, re.DOTALL)
        snippets = re.findall(r'class="VwiC3b[^"]*"[^>]*>(.*?)</div>', html, re.DOTALL)
        for i, t in enumerate(titles[:num]):
            s = snippets[i] if i < len(snippets) else ""
            clean_t = re.sub(r'<[^>]+>', '', t).strip()
            clean_s = re.sub(r'<[^>]+>', '', s).strip()
            price = re.search(r'\$[\d,]+', clean_t + clean_s)
            results.append({"title": clean_t, "snippet": clean_s[:300],
                            "url": f"https://google.com/search?q={encoded}",
                            "price": price.group(0) if price else None})
    except Exception as e:
        results.append({"title": f"Search error", "snippet": str(e), "url": "#", "price": None})
    return results

def fetch_page(url, label):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            html = r.read().decode("utf-8", errors="ignore")
        text = re.sub(r'<[^>]+>', ' ', html)
        text = re.sub(r'\s+', ' ', text)
        keywords = ["ATTO", "deal", "offer", "discount", "$", "clearance", "EOFY", "special"]
        sentences = [s.strip() for s in text.split('.') if any(k in s for k in keywords)][:4]
        snippet = ". ".join(sentences) if sentences else "No specific deals found on this page."
        price = re.search(r'\$[\d,]+', snippet)
        return {"title": label, "snippet": snippet[:500], "url": url,
                "price": price.group(0) if price else None}
    except Exception as e:
        return {"title": label, "snippet": f"Could not fetch: {e}", "url": url, "price": None}

def run_search():
    results = []
    year = datetime.date.today().year
    for q in [
        f"BYD ATTO 3 deal sale Melbourne Victoria {year}",
        "BYD ATTO 3 EOFY discount clearance Melbourne dealer",
        "BYD ATTO 3 price drop special offer Victoria Australia",
        "BYD ATTO 3 EVO launch date Australia old model clearance",
    ]:
        print(f"Searching: {q}")
        results.extend(google_search(q, 3))
    for url, label in [
        ("https://bydautomotive.com.au/offers", "BYD Australia Official Offers"),
        ("https://www.carsales.com.au/cars/byd/atto-3/?q=%28State.Which.State%3DVic%29", "carsales.com.au BYD ATTO 3 VIC"),
    ]:
        print(f"Fetching: {label}")
        results.append(fetch_page(url, label))
    return results

def build_email(results, date_str):
    lines = [
        f"<h2 style='color:#003087'>BYD ATTO 3 Melbourne Deal Report — {date_str}</h2>",
        "<p>Your daily automated search for BYD ATTO 3 deals in Melbourne ahead of EOFY 30 June 2026.</p><hr>",
    ]
    seen, shown = set(), 0
    for r in sorted(results, key=lambda x: bool(x.get("price")), reverse=True):
        key = r.get("title","")[:50]
        if key in seen or not key.strip(): continue
        seen.add(key); shown += 1
        lines.append(f"<h3><a href='{r['url']}'>{r['title']}</a></h3>")
        if r.get("price"):
            lines.append(f"<p><b style='color:red'>Price: {r['price']}</b></p>")
        lines.append(f"<p>{r.get('snippet','')}</p><hr>")
        if shown >= 12: break
    if shown == 0:
        lines.append("<p><i>No deals found today. Will check again tomorrow.</i></p><hr>")
    lines.append("<p style='color:gray;font-size:11px'>Automated alert via GitHub Actions. Runs until 30 June 2026.</p>")
    return "\n".join(lines)

def send_email(subject, html):
    if not GMAIL_APP_PW:
        print("ERROR: GMAIL_APP_PASSWORD not set in GitHub Secrets"); return False
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject; msg["From"] = FROM_EMAIL; msg["To"] = TO_EMAIL
    msg.attach(MIMEText(html, "html"))
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context()) as s:
            s.login(FROM_EMAIL, GMAIL_APP_PW)
            s.sendmail(FROM_EMAIL, TO_EMAIL, msg.as_string())
        print(f"✅ Email sent to {TO_EMAIL}"); return True
    except Exception as e:
        print(f"❌ Failed: {e}"); return False

if __name__ == "__main__":
    today = datetime.date.today().strftime("%d %B %Y")
    print(f"=== BYD ATTO 3 Tracker — {today} ===")
    results = run_search()
    send_email(f"[BYD ATTO 3 Deal Alert] {today}", build_email(results, today))
    print("Done.")
