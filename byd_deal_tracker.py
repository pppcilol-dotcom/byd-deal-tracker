import smtplib, ssl, os, datetime, urllib.request, urllib.parse, re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

TO_EMAIL = "pppcilol@gmail.com"
FROM_EMAIL = "pppcilol@gmail.com"
GMAIL_APP_PW = os.environ.get("GMAIL_APP_PASSWORD", "")

def google_search(query, num=5):
    """Search Google and extract results."""
    results = []
    try:
        encoded = urllib.parse.quote_plus(query)
        url = f"https://www.google.com/search?q={encoded}&num={num}&gl=au&hl=en"
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.0.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-AU,en;q=0.5",
        })
        with urllib.request.urlopen(req, timeout=20) as r:
            html = r.read().decode("utf-8", errors="ignore")
        
        # Extract search results
        pattern = r'<div class="g".*?<h3[^>]*>(.*?)</h3>.*?<div[^>]*class="[^"]*VwiC3b[^"]*"[^>]*>(.*?)</div>.*?<a href="([^"]*)"'
        matches = re.findall(pattern, html, re.DOTALL)
        
        for title, snippet, link in matches[:num]:
            clean_title = re.sub(r'<[^>]+>', '', title).strip()
            clean_snippet = re.sub(r'<[^>]+>', '', snippet).strip()
            price = re.search(r'\$[\d,]+(?:\.\d{2})?', clean_title + " " + clean_snippet)
            
            # Fix relative URLs
            if link.startswith('/url?q='):
                link = 'https://google.com' + link
            elif link.startswith('/'):
                link = 'https://google.com' + link
            
            results.append({
                "title": clean_title,
                "snippet": clean_snippet[:400],
                "url": link,
                "price": price.group(0) if price else None
            })
    except Exception as e:
        results.append({"title": "Search error", "snippet": str(e), "url": "#", "price": None})
    return results

def run_search():
    """Run all searches for BYD deals."""
    year = datetime.date.today().year
    all_results = []
    
    queries = [
        f"BYD ATTO 3 deal sale Melbourne Victoria {year} price",
        "BYD ATTO 3 EOFY discount clearance Melbourne 2026",
        "BYD ATTO 3 special offer drive away price Australia",
        "BYD ATTO 3 old model stock clearance before EVO",
        "site:carsguide.com.au BYD ATTO 3 price Melbourne",
        "site:whichcar.com.au BYD ATTO 3 review price",
    ]
    
    for q in queries:
        print(f"Searching: {q}")
        all_results.extend(google_search(q, num=3))
    
    # Remove duplicates based on title
    seen = set()
    unique = []
    for r in all_results:
        key = r.get("title", "")[:40].lower()
        if key and key not in seen:
            seen.add(key)
            unique.append(r)
    
    return unique

def build_email(results, date_str):
    """Build HTML email from search results."""
    lines = [
        f"<h2 style='color:#003087;font-family:Arial,sans-serif'>BYD ATTO 3 Melbourne Deal Report — {date_str}</h2>",
        "<p style='font-family:Arial,sans-serif'>Your daily automated search for BYD ATTO 3 deals in Melbourne.</p>",
        "<p style='font-family:Arial,sans-serif;color:#666'><i>Monitoring until EOFY 30 June 2026. Target: old ATTO 3 clearance before EVO launch.</i></p>",
        "<hr style='border:none;border-top:1px solid #ddd'>",
    ]
    
    # Sort results with prices first
    results_with_price = [r for r in results if r.get("price")]
    results_without = [r for r in results if not r.get("price")]
    sorted_results = results_with_price + results_without
    
    shown = 0
    for r in sorted_results[:15]:
        title = r.get("title", "Untitled")
        snippet = r.get("snippet", "")
        url = r.get("url", "#")
        price = r.get("price")
        
        lines.append(f"<h3 style='font-family:Arial,sans-serif;margin-bottom:5px'><a href='{url}' style='color:#003087;text-decoration:none'>{title}</a></h3>")
        
        if price:
            lines.append(f"<p style='margin:5px 0'><b style='color:#d32f2f;font-size:16px'>💰 Price found: {price}</b></p>")
        
        if snippet:
            lines.append(f"<p style='font-family:Arial,sans-serif;color:#333;margin:5px 0'>{snippet}</p>")
        
        lines.append("<hr style='border:none;border-top:1px solid #eee;margin:15px 0'>")
        shown += 1
    
    if shown == 0:
        lines.append("<p style='font-family:Arial,sans-serif'><i>No specific deals found today. Will check again tomorrow morning at 8am.</i></p>")
    
    lines.append("<p style='font-family:Arial,sans-serif;color:#999;font-size:11px;margin-top:20px'>")
    lines.append("This is an automated daily alert powered by GitHub Actions.<br>")
    lines.append("Runs every weekday at 8:00 AM Melbourne time until 30 June 2026.<br>")
    lines.append("Contact: pppcilol@gmail.com</p>")
    
    return "\n".join(lines)

def send_email(subject, html):
    """Send email via Gmail."""
    if not GMAIL_APP_PW:
        print("ERROR: GMAIL_APP_PASSWORD not set"); return False
    
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = FROM_EMAIL
    msg["To"] = TO_EMAIL
    msg.attach(MIMEText(html, "html"))
    
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context()) as s:
            s.login(FROM_EMAIL, GMAIL_APP_PW)
            s.sendmail(FROM_EMAIL, TO_EMAIL, msg.as_string())
        print(f"✅ Email sent to {TO_EMAIL}")
        return True
    except Exception as e:
        print(f"❌ Failed: {e}")
        return False

if __name__ == "__main__":
    today = datetime.date.today().strftime("%d %B %Y")
    print(f"=== BYD ATTO 3 Tracker — {today} ===")
    
    results = run_search()
    print(f"Found {len(results)} unique results")
    
    email_body = build_email(results, today)
    send_email(f"[BYD ATTO 3 Deal Alert] {today}", email_body)
    print("Done.")
