import requests, json, urllib3, sys
urllib3.disable_warnings()
sys.stdout.reconfigure(encoding='utf-8')

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
}
session = requests.Session()
session.headers.update(headers)

# Step 1: Get session cookies from main page
main = session.get('https://www.casablanca-bourse.com/market-data/cours', verify=False, timeout=15)
print("Cookies obtained:", len(session.cookies))

# Step 2: Call API with cookies
api_url = "https://www.casablanca-bourse.com/api/boursenova/stock-historical?instrument=IAM&market=comptant&type=actions&startDate=2025-06-30&endDate=2026-06-30&pageNumber=1&pageSize=5"
api_headers = {
    'Accept': 'application/json, text/plain, */*',
    'Referer': 'https://www.casablanca-bourse.com/market-data/cours',
}
r = session.get(api_url, headers=api_headers, verify=False, timeout=15)
data = r.json()
items = data.get('items', [])
total = data.get('totalCount', 0)
print("Total count:", total)
print("Returned items:", len(items))

if items:
    print("First item keys:", list(items[0].keys()))
    for i, item in enumerate(items[:3]):
        print(f"\n--- Item {i} ---")
        print(json.dumps(item, indent=2, ensure_ascii=False))
