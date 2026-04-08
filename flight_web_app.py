{\rtf1\ansi\ansicpg936\cocoartf2821
\cocoatextscaling0\cocoaplatform0{\fonttbl\f0\fswiss\fcharset0 Helvetica;}
{\colortbl;\red255\green255\blue255;}
{\*\expandedcolortbl;;}
\paperw11900\paperh16840\margl1440\margr1440\vieww11520\viewh8400\viewkind0
\pard\tx566\tx1133\tx1700\tx2267\tx2834\tx3401\tx3968\tx4535\tx5102\tx5669\tx6236\tx6803\pardirnatural\partightenfactor0

\f0\fs24 \cf0 # flight_web_app.py\
# \uc0\u55356 \u57104  \u29983 \u20135 \u32423 \u29256 \u26412 \u65288 \u31283 \u23450 \u25235 \u20215 \u26684 \u65306 \u20248 \u20808 Playwright\u65292 \u20854 \u27425 HTTP\u22238 \u36864 \u65289 \
\
import re\
import time\
from datetime import datetime\
from flask import Flask, request, jsonify\
import requests\
\
app = Flask(__name__)\
\
CACHE_TTL = 10\
TIMEOUT = 15\
\
cache = \{\}\
last_fetch = \{\}\
\
USE_PLAYWRIGHT = False\
try:\
    from playwright.sync_api import sync_playwright\
    USE_PLAYWRIGHT = True\
except Exception:\
    USE_PLAYWRIGHT = False\
\
\
def build_url(from_city, to_city, date):\
    return f"https://flights.ctrip.com/online/list/oneway-\{from_city\}-\{to_city\}?depdate=\{date\}"\
\
\
def fetch_with_playwright(url):\
    with sync_playwright() as p:\
        browser = p.chromium.launch(headless=True)\
        page = browser.new_page()\
        page.goto(url, timeout=TIMEOUT * 1000)\
        page.wait_for_timeout(3000)\
        content = page.content()\
        browser.close()\
\
    prices = re.findall(r'\'a5\\\\s?(\\\\d+)', content)\
    prices = [int(p) for p in prices if int(p) > 500]\
\
    if prices:\
        return min(prices), prices[:10]\
    return None, []\
\
\
def fetch_with_http(url):\
    headers = \{\
        "User-Agent": "Mozilla/5.0",\
        "Accept-Language": "zh-CN,zh;q=0.9"\
    \}\
    resp = requests.get(url, headers=headers, timeout=TIMEOUT)\
    html = resp.text\
\
    prices = re.findall(r'\'a5\\\\s?(\\\\d+)', html)\
    prices = [int(p) for p in prices if int(p) > 500]\
\
    if prices:\
        return min(prices), prices[:10]\
    return None, []\
\
\
def fetch_prices(url):\
    try:\
        if USE_PLAYWRIGHT:\
            return fetch_with_playwright(url)\
        else:\
            return fetch_with_http(url)\
    except Exception as e:\
        return None, [str(e)]\
\
\
@app.route("/")\
def index():\
    return """\
<!DOCTYPE html>\
<html>\
<head>\
<meta charset="utf-8" />\
<title>FlightPulse Pro</title>\
</head>\
<body>\
<h1>\uc0\u9992 \u65039  FlightPulse Pro</h1>\
\
<div>\
\uc0\u20986 \u21457 \u22320 : <input id="from" value="BJS" />\
\uc0\u30446 \u30340 \u22320 : <input id="to" value="TYO" />\
\uc0\u26085 \u26399 : <input id="date" value="2026-04-10" />\
<button onclick="startSearch()">\uc0\u26597 \u35810 </button>\
</div>\
\
<h2 id="price">\uc0\u35831 \u36755 \u20837 \u26465 \u20214 </h2>\
<p id="time"></p>\
\
<script>\
let timer = null;\
\
function startSearch() \{\
    const from = document.getElementById("from").value;\
    const to = document.getElementById("to").value;\
    const date = document.getElementById("date").value;\
\
    if (timer) clearInterval(timer);\
\
    async function fetchData() \{\
        const res = await fetch(`/data?from=$\{from\}&to=$\{to\}&date=$\{date\}`);\
        const data = await res.json();\
\
        if (data.min_price) \{\
            document.getElementById("price").innerText = "\uc0\u26368 \u20302 \u20215 : \'a5" + data.min_price;\
            document.getElementById("time").innerText = "\uc0\u26356 \u26032 \u26102 \u38388 : " + data.time;\
        \} else \{\
            document.getElementById("price").innerText = "\uc0\u26242 \u26080 \u25968 \u25454 ";\
        \}\
    \}\
\
    fetchData();\
    timer = setInterval(fetchData, 5000);\
\}\
</script>\
</body>\
</html>\
"""\
\
\
@app.route("/data")\
def data():\
    from_city = request.args.get("from", "BJS")\
    to_city = request.args.get("to", "TYO")\
    date = request.args.get("date", "2026-04-10")\
\
    key = f"\{from_city\}|\{to_city\}|\{date\}"\
    now = time.time()\
\
    if key not in last_fetch or now - last_fetch[key] > CACHE_TTL:\
        url = build_url(from_city, to_city, date)\
        min_price, samples = fetch_prices(url)\
\
        cache[key] = \{\
            "time": datetime.now().strftime("%H:%M:%S"),\
            "min_price": min_price,\
            "samples": samples\
        \}\
        last_fetch[key] = now\
\
    return jsonify(cache.get(key, \{"min_price": None\}))\
\
\
if __name__ == "__main__":\
    import os\
    port = int(os.environ.get("PORT", 8000))\
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)}