import urllib.request
import json
import sqlite3
import time

def run_test():
    print("=== STARTING PHASE 2 END-TO-END VERIFICATION ===")
    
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
            print(f"Logged in successfully. Token obtained.")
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
                # Create one
                print("No category found, creating one...")
                create_data = json.dumps({
                    "name": "Verification Category",
                    "track_id": 1,
                    "refresh_cadence": "Monthly",
                    "keywords": "test",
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

    # 3. Create mock CSV data to test cleaning rules
    # Row 1: Headers
    # Row 2: ASIN_A, 50,000 (Valid)
    # Row 3: ASIN_A, 50,000 (Duplicate ASIN+revenue)
    # Row 4: ASIN_B, 50,000 (Duplicate revenue-only)
    # Row 5: ASIN_C, 5,000 (Under 10k threshold)
    # Row 6: ASIN_D, 20,000 (Valid, lower than Row 2, checks sort)
    # Row 7: ASIN_E, 0 (Zero revenue)
    csv_lines = [
        "Rank,ASIN,Product Title,Brand,Price,Monthly Units,Monthly Revenue",
        "1,ASIN_A,Product A,Brand A,100,500,50000",
        "2,ASIN_A,Product A,Brand A,100,500,50000",
        "3,ASIN_B,Product B,Brand B,100,500,50000",
        "4,ASIN_C,Product C,Brand C,50,100,5000",
        "5,ASIN_D,Product D,Brand D,200,100,20000",
        "6,ASIN_E,Product E,Brand E,0,0,0"
    ]
    csv_data = "\n".join(csv_lines)
    
    # 4. Upload file using multipart/form-data
    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="test_helium10.csv"\r\n'
        f"Content-Type: text/csv\r\n\r\n"
        f"{csv_data}\r\n"
        f"--{boundary}--\r\n"
    ).encode("utf-8")
    
    upload_url = f"http://127.0.0.1:8000/api/categories/{category_id}/helium10-upload"
    req_upload = urllib.request.Request(
        upload_url,
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Authorization": f"Bearer {token}"
        }
    )
    
    print("\n=== UPLOADING HELIUM-10 FILE ===")
    try:
        with urllib.request.urlopen(req_upload) as res:
            stats = json.loads(res.read().decode())
            print("Helium-10 clean response stats:")
            print(f" - Raw Rows Uploaded: {stats['raw_count']}")
            print(f" - Filtered Out (Threshold): {stats['filtered_count']}")
            print(f" - Duplicate Rows Removed: {stats['duplicate_count']}")
            print(f" - Cleaned Rows: {stats['cleaned_count']}")
            print(f" - Cleaned Monthly Revenue: Rs. {stats['total_revenue']}")
            
            # Expected values:
            # raw = 6
            # filtered = 2 (ASIN_C with 5000, ASIN_E with 0)
            # duplicates = 2 (ASIN_A duplicate + ASIN_B duplicate revenue)
            # cleaned = 2 (ASIN_A, ASIN_D)
            # total revenue = 50,000 + 20,000 = 70,000
            assert stats['raw_count'] == 6
            assert stats['filtered_count'] == 2
            assert stats['duplicate_count'] == 2
            assert stats['cleaned_count'] == 2
            assert stats['total_revenue'] == 70000
            print(">>> CLEANING STATS ALIGN WITH EXPECTED MATH PERFECTION! <<<")
    except urllib.error.HTTPError as e:
        print(f"Upload failed (HTTP {e.code}): {e.read().decode()}")
        return
    except Exception as e:
        print(f"Upload failed: {e}")
        return

    # 5. Fetch Cleaned data preview to verify sorting
    data_url = f"http://127.0.0.1:8000/api/categories/{category_id}/helium10-data"
    req_data = urllib.request.Request(data_url, headers={"Authorization": f"Bearer {token}"})
    
    print("\n=== VERIFYING SORT ORDER AND METADATA ===")
    try:
        with urllib.request.urlopen(req_data) as res:
            res_data = json.loads(res.read().decode())
            skus = res_data["skus"]
            print(f"SKUs returned: {len(skus)}")
            for idx, s in enumerate(skus):
                print(f" Rank {idx+1}: ASIN={s['asin']}, Revenue=Rs. {s['revenue']}, Brand='{s['brand']}', Title='{s['title']}'")
            
            # Check sorting: first SKU should be ASIN_A (50,000), second should be ASIN_D (20,000)
            assert skus[0]["asin"] == "ASIN_A"
            assert skus[1]["asin"] == "ASIN_D"
            print(">>> DATA SORTING HIGH-TO-LOW VERIFIED! <<<")
    except Exception as e:
        print(f"Data verification failed: {e}")
        return

    # 6. Fetch calculated TAM
    tam_url = f"http://127.0.0.1:8000/api/categories/{category_id}/tam"
    req_tam = urllib.request.Request(tam_url, headers={"Authorization": f"Bearer {token}"})
    
    print("\n=== VERIFYING AUTOMATED TAM CALCULATIONS ===")
    try:
        with urllib.request.urlopen(req_tam) as res:
            tam = json.loads(res.read().decode())
            print(f"Amazon TAM (annual, Crores): {tam['amazon_tam']} Cr")
            print(f"Flipkart Multiplier: {tam['flipkart_multiplier']}")
            print(f"Flipkart TAM (Crores): {tam['flipkart_tam']} Cr")
            print(f"Total Marketplace TAM: {tam['marketplace_tam']} Cr")
            print(f"Blinkit TAM (manual, input): {tam['blinkit_tam']} Cr")
            print(f"Qcomm Multiplier: {tam['qcomm_multiplier']}")
            print(f"Total Qcomm TAM: {tam['qcomm_tam']} Cr")
            print(f"Total E-comm TAM: {tam['total_ecomm_tam']} Cr")
            
            # Expected math:
            # Monthly revenue sum = 70,000
            # Annual revenue = 70,000 * 12 = 840,000
            # Crores conversion = 840,000 / 10,000,000 = 0.084 Cr
            # Amazon TAM = 0.084 Cr
            # Flipkart TAM = 0.084 * 0.50 = 0.042 Cr
            # Marketplace TAM = 0.084 + 0.042 = 0.126 Cr
            # Total E-comm TAM = 0.126 + 0.0 = 0.126 Cr
            assert abs(tam['amazon_tam'] - 0.084) < 1e-6
            assert abs(tam['flipkart_tam'] - 0.042) < 1e-6
            assert abs(tam['marketplace_tam'] - 0.126) < 1e-6
            assert abs(tam['total_ecomm_tam'] - 0.126) < 1e-6
            print(">>> AUTOMATED TAM MATHEMATICAL INTEGRITY SECURED! <<<")
    except Exception as e:
        print(f"TAM verification failed: {e}")
        return

    # 7. Update Blinkit TAM and multipliers via PUT
    update_data = json.dumps({
        "blinkit_tam": 10.0,
        "flipkart_multiplier": 0.60,
        "qcomm_multiplier": 2.5
    }).encode("utf-8")
    
    req_update = urllib.request.Request(
        tam_url,
        data=update_data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}"
        },
        method="PUT"
    )
    
    print("\n=== UPDATING TAM MULTIPLIERS AND BLINKIT TAM ===")
    try:
        with urllib.request.urlopen(req_update) as res:
            tam_upd = json.loads(res.read().decode())
            print(f"Updated Flipkart Multiplier: {tam_upd['flipkart_multiplier']}")
            print(f"Updated Flipkart TAM: {tam_upd['flipkart_tam']} Cr")
            print(f"Updated Marketplace TAM: {tam_upd['marketplace_tam']} Cr")
            print(f"Updated Blinkit TAM: {tam_upd['blinkit_tam']} Cr")
            print(f"Updated Qcomm Multiplier: {tam_upd['qcomm_multiplier']}")
            print(f"Updated Qcomm TAM: {tam_upd['qcomm_tam']} Cr")
            print(f"Updated Total E-commerce TAM: {tam_upd['total_ecomm_tam']} Cr")
            
            # Expected math:
            # Amazon TAM = 0.084
            # Flipkart TAM = 0.084 * 0.60 = 0.0504
            # Marketplace TAM = 0.084 + 0.0504 = 0.1344
            # Blinkit TAM = 10.0
            # Qcomm TAM = 10.0 * 2.5 = 25.0
            # Total Ecomm TAM = 0.1344 + 25.0 = 25.1344
            assert abs(tam_upd['flipkart_tam'] - 0.0504) < 1e-6
            assert abs(tam_upd['marketplace_tam'] - 0.1344) < 1e-6
            assert abs(tam_upd['qcomm_tam'] - 25.0) < 1e-6
            assert abs(tam_upd['total_ecomm_tam'] - 25.1344) < 1e-6
            print(">>> DYNAMIC MULTIPLIER AND RECALCULATION VALIDATED! <<<")
    except Exception as e:
        print(f"TAM update failed: {e}")
        return

    # 8. Query sqlite directly to show stored data
    print("\n=== VERIFYING DATABASE PERSISTENCE DIRECTLY VIA SQL QUERY ===")
    try:
        conn = sqlite3.connect("whitespace.db")
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, category_id, filename, raw_count, filtered_count, duplicate_count, cleaned_count, total_revenue FROM helium10_uploads")
        row_up = cursor.fetchone()
        print(f"Helium10 Upload record: ID={row_up[0]}, CategoryID={row_up[1]}, File='{row_up[2]}', Raw={row_up[3]}, Filtered={row_up[4]}, Dups={row_up[5]}, Cleaned={row_up[6]}, Revenue={row_up[7]}")
        
        cursor.execute("SELECT count(*) FROM amazon_cleaned_sku_data WHERE category_id = ?", (category_id,))
        cleaned_sku_count = cursor.fetchone()[0]
        print(f"Number of cleaned rows stored in 'amazon_cleaned_sku_data': {cleaned_sku_count}")
        
        cursor.execute("SELECT category_id, amazon_tam, flipkart_tam, marketplace_tam, qcomm_tam, total_ecomm_tam FROM tam_calculations WHERE category_id = ?", (category_id,))
        row_tam = cursor.fetchone()
        print(f"TAM Calculation record: CategoryID={row_tam[0]}, Amazon={row_tam[1]} Cr, Flipkart={row_tam[2]} Cr, Marketplace={row_tam[3]} Cr, Qcomm={row_tam[4]} Cr, TotalEcomm={row_tam[5]} Cr")
        
        conn.close()
        print("=== ALL TESTS PASSED SUCCESSFULLY! ===")
    except Exception as e:
        print(f"Database query failed: {e}")

if __name__ == "__main__":
    run_test()
