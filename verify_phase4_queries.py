import urllib.request
import json
import sqlite3

def run_test():
    print("=== STARTING PHASE 4 DYNAMIC QUERIES VERIFICATION ===")
    
    # 1. Login to get JWT Token
    login_url = "http://127.0.0.1:8000/api/auth/login"
    login_data = json.dumps({
        "username": "analyst",
        "password": "analyst123"
    }).encode("utf-8")
    
    req = urllib.request.Request(
        login_url, 
        data=login_data, 
        headers={"Content-Type": "application/json"}
    )
    
    try:
        with urllib.request.urlopen(req) as res:
            res_data = json.loads(res.read().decode())
            token = res_data["access_token"]
            print("Logged in successfully. Token obtained.")
    except Exception as e:
        print(f"Login failed: {e}")
        return

    # 2. Get category (create one if none exists)
    categories_url = "http://127.0.0.1:8000/api/categories"
    req_cat = urllib.request.Request(categories_url, headers={"Authorization": f"Bearer {token}"})
    
    try:
        with urllib.request.urlopen(req_cat) as res:
            categories = json.loads(res.read().decode())
            if not categories:
                print("No category found, creating one...")
                create_data = json.dumps({
                    "name": "Phase 4 Scalp Treatment",
                    "track_id": 1,
                    "refresh_cadence": "Monthly",
                    "keywords": "rosemary, serum, greasy, burn, lavender",
                    "geography": "India"
                }).encode("utf-8")
                req_create = urllib.request.Request(
                    categories_url,
                    data=create_data,
                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"}
                )
                with urllib.request.urlopen(req_create) as res_c:
                    category = json.loads(res_c.read().decode())
            else:
                category = categories[0]
            category_id = category["id"]
            print(f"Target Category: '{category['name']}' (ID: {category_id})")
    except Exception as e:
        print(f"Category setup failed: {e}")
        return

    # 3. Call fetch-signals POST endpoint without query first to fetch all 12 reviews
    fetch_url = f"http://127.0.0.1:8000/api/categories/{category_id}/fetch-signals"
    req_fetch = urllib.request.Request(
        fetch_url,
        data=b"", # POST request
        headers={"Authorization": f"Bearer {token}"}
    )
    
    print("\n=== TRIGGERING SIGNALS RETRIEVAL FOR ALL TOPICS (EXPECT >= 10 POSTS) ===")
    try:
        with urllib.request.urlopen(req_fetch) as res:
            signals = json.loads(res.read().decode())
            print(f"Total Reddit Posts fetched: {len(signals['posts'])}")
            assert len(signals['posts']) >= 10
            print(">>> VERIFIED: DATASET CONTAINS AT LEAST 10 REVIEWS! <<<")
    except urllib.error.HTTPError as e:
        print(f"Signals fetch failed (HTTP {e.code}): {e.read().decode()}")
        return

    # 4. Call signals GET endpoint with focus query 'rosemary'
    query = "rosemary"
    query_url = f"http://127.0.0.1:8000/api/categories/{category_id}/signals?query={query}"
    req_query = urllib.request.Request(
        query_url,
        headers={"Authorization": f"Bearer {token}"}
    )
    
    print(f"\n=== GETTING FILTERED SIGNALS FOR FOCUS KEYWORD '{query}' ===")
    try:
        with urllib.request.urlopen(req_query) as res:
            signals_filtered = json.loads(res.read().decode())
            print(f"Filtered Reddit Posts containing '{query}': {len(signals_filtered['posts'])}")
            for p in signals_filtered['posts']:
                print(f" - [ID: {p['post_id']}] Sentiment: {p['sentiment_label']} | Score: {p['sentiment_score']}")
                print(f"   Title: {p['title']}")
                # Assert keyword is present in title or body
                assert (query.lower() in p['title'].lower() or query.lower() in p['body'].lower())
            print(f">>> VERIFIED: ALL RETURNED POSTS CONTAIN FOCUS KEYWORD '{query}'! <<<")
    except urllib.error.HTTPError as e:
        print(f"Filtered get failed (HTTP {e.code}): {e.read().decode()}")
        return

    # 5. Call fetch-signals POST endpoint with custom search query 'niacinamide'
    search_query = "niacinamide"
    search_url = f"http://127.0.0.1:8000/api/categories/{category_id}/fetch-signals?query={search_query}"
    req_search = urllib.request.Request(
        search_url,
        data=b"", # POST request
        headers={"Authorization": f"Bearer {token}"}
    )
    
    print(f"\n=== TRIGGERING CUSTOM SEARCH FOR KEYWORD '{search_query}' ===")
    try:
        with urllib.request.urlopen(req_search) as res:
            signals_searched = json.loads(res.read().decode())
            print(f"Reddit Posts returned for custom search '{search_query}': {len(signals_searched['posts'])}")
            for p in signals_searched['posts']:
                print(f" - [ID: {p['post_id']}] Sentiment: {p['sentiment_label']} | Score: {p['sentiment_score']}")
                print(f"   Title: {p['title']}")
                assert (search_query.lower() in p['title'].lower() or search_query.lower() in p['body'].lower())
            print(f">>> VERIFIED: CUSTOM SEARCH AND RETRIEVAL COMPLETED FOR '{search_query}'! <<<")
    except urllib.error.HTTPError as e:
        print(f"Search fetch failed (HTTP {e.code}): {e.read().decode()}")
        return

    # 6. Query SQLite directly to verify db entries count
    print("\n=== QUERYING SQLITE DATABASE FOR TOTAL POSTS COUNT ===")
    try:
        conn = sqlite3.connect("whitespace.db")
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM reddit_posts WHERE category_id = ?", (category_id,))
        count = cursor.fetchone()[0]
        print(f"Total Reddit Posts in database for category {category_id}: {count}")
        
        # Select first theme
        cursor.execute("SELECT id, theme_name, theme_type, sentiment_score FROM reddit_themes WHERE category_id = ? LIMIT 3", (category_id,))
        themes = cursor.fetchall()
        print("\n--- SAMPLE STORED THEMES ---")
        for t in themes:
            print(f" ID={t[0]} | Name='{t[1]}' | Type='{t[2]}' | Polarity={t[3]}")
            
        conn.close()
        print("\n=== ALL TEST CHECKS PASSED SUCCESSFULLY! ===")
    except Exception as e:
        print(f"Database query failed: {e}")

if __name__ == "__main__":
    run_test()
