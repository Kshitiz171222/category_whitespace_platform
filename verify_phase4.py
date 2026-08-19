import urllib.request
import json
import sqlite3

def run_test():
    print("=== STARTING PHASE 4 END-TO-END VERIFICATION ===")
    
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

    # 3. Call fetch-signals POST endpoint
    fetch_url = f"http://127.0.0.1:8000/api/categories/{category_id}/fetch-signals"
    req_fetch = urllib.request.Request(
        fetch_url,
        data=b"", # POST request
        headers={"Authorization": f"Bearer {token}"}
    )
    
    print("\n=== TRIGGERING AUTOMATED SIGNAL RETRIEVAL ===")
    try:
        with urllib.request.urlopen(req_fetch) as res:
            signals = json.loads(res.read().decode())
            print("Signals fetched and analyzed successfully.")
            print(f" - Trends Average Index: {signals['trends_average']}")
            print(f" - Trends WoW Growth: {signals['trends_wow_growth']*100}%")
            print(f" - Trends MoM Growth: {signals['trends_mom_growth']*100}%")
            print(f" - Trends Time-Series Data Points: {len(signals['trends'])}")
            print(f" - Reddit Posts Analyzed: {len(signals['posts'])}")
            
            # Basic validation
            assert len(signals['trends']) > 0
            assert len(signals['posts']) > 0
            print(">>> SIGNAL API VALIDATIONS PASSED! <<<")
    except urllib.error.HTTPError as e:
        print(f"Signals fetch failed (HTTP {e.code}): {e.read().decode()}")
        return

    # 4. Query SQLite Database directly to inspect real stored records
    print("\n=== QUERYING SQLITE DATABASE FOR STORED SIGNALS ===")
    try:
        conn = sqlite3.connect("whitespace.db")
        cursor = conn.cursor()
        
        # A. Inspect google_trends_data
        print("\n--- GOOGLE_TRENDS_DATA ROWS (First 5 Weekly Rows) ---")
        cursor.execute("SELECT id, keyword, date, search_index, created_at FROM google_trends_data WHERE category_id = ? ORDER BY date ASC LIMIT 5", (category_id,))
        trends_rows = cursor.fetchall()
        for tr in trends_rows:
            print(f" ID={tr[0]} | Keyword='{tr[1]}' | Date='{tr[2]}' | Index={tr[3]} | CreatedAt='{tr[4]}'")
        assert len(trends_rows) == 5
        
        # B. Inspect reddit_posts
        print("\n--- REDDIT_POSTS ROWS (First 3 Rows) ---")
        cursor.execute("SELECT id, post_id, title, score, comment_count, sentiment_score, sentiment_label, posted_at FROM reddit_posts WHERE category_id = ? ORDER BY posted_at DESC LIMIT 3", (category_id,))
        post_rows = cursor.fetchall()
        post_ids = []
        for pr in post_rows:
            print(f" ID={pr[0]} | PostID='{pr[1]}' | Score={pr[3]} | Comments={pr[4]} | Polarity={pr[5]} | Sentiment='{pr[6]}' | PostedAt='{pr[7]}'")
            print(f"   Title: '{pr[2]}'")
            post_ids.append(pr[0])
        assert len(post_rows) > 0
        
        # C. Inspect reddit_themes
        print("\n--- REDDIT_THEMES ROWS (Themes for the above posts) ---")
        cursor.execute("SELECT id, post_id, theme_type, theme_name, sentiment_score FROM reddit_themes WHERE category_id = ?", (category_id,))
        theme_rows = cursor.fetchall()
        for thr in theme_rows:
            print(f" ID={thr[0]} | PostID={thr[1]} | Type='{thr[2]}' | ThemeName='{thr[3]}' | SentimentPolarity={thr[4]}")
        assert len(theme_rows) > 0
        
        conn.close()
        print("\n=== ALL DATABASE CHECKS PASSED SUCCESSFULLY! ===")
    except Exception as e:
        print(f"Database query failed: {e}")

if __name__ == "__main__":
    run_test()
