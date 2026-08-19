import urllib.request
import json
import sqlite3
import time

def run_test():
    print("=== STARTING END-TO-END VERIFICATION ===")
    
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
            print(f"Logged in successfully. User: {res_data['username']}, Role: {res_data['role']}")
            print(f"JWT Token: {token[:15]}...")
    except Exception as e:
        print(f"Login failed: {e}")
        return

    # 2. Get Tracks
    tracks_url = "http://127.0.0.1:8000/api/tracks"
    req_tracks = urllib.request.Request(
        tracks_url,
        headers={"Authorization": f"Bearer {token}"}
    )
    
    try:
        with urllib.request.urlopen(req_tracks) as res:
            tracks = json.loads(res.read().decode())
            print(f"Fetched tracks: {len(tracks)} tracks found.")
            for t in tracks:
                print(f" - ID: {t['id']}, Code: {t['code']}, Name: {t['name']}")
            track_id = tracks[0]["id"] # Use first track ID
    except Exception as e:
        print(f"Fetching tracks failed: {e}")
        return

    # 3. Create a Test Category
    create_url = "http://127.0.0.1:8000/api/categories"
    category_data = json.dumps({
        "name": "Test Scalp Serum",
        "track_id": track_id,
        "keywords": "test, scalp, serum",
        "geography": "India (E-Commerce)",
        "refresh_cadence": "Monthly",
        "notes": "Created via API verification script"
    }).encode("utf-8")
    
    req_create = urllib.request.Request(
        create_url,
        data=category_data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}"
        }
    )
    
    try:
        with urllib.request.urlopen(req_create) as res:
            created_cat = json.loads(res.read().decode())
            print(f"Created category successfully: '{created_cat['name']}' (ID: {created_cat['id']})")
    except Exception as e:
        print(f"Creating category failed: {e}")
        return

    # 4. Verify Database Persistence (Run direct SQLite SQL query)
    print("\n=== VERIFYING PERSISTENCE DIRECTLY VIA SQLITE SQL QUERY ===")
    try:
        conn = sqlite3.connect("whitespace.db")
        cursor = conn.cursor()
        
        # Select from categories table
        cursor.execute("SELECT id, name, track_id, refresh_cadence, geography, notes, created_at FROM categories")
        rows = cursor.fetchall()
        
        print(f"Number of rows found in 'categories' table: {len(rows)}")
        for row in rows:
            print(f"Row details: ID={row[0]}, Name='{row[1]}', Track_ID={row[2]}, Cadence='{row[3]}', Geography='{row[4]}', Notes='{row[5]}', Created={row[6]}")
            
        conn.close()
    except Exception as e:
        print(f"Database direct query failed: {e}")

if __name__ == "__main__":
    # Wait for server startup just in case
    time.sleep(2)
    run_test()
