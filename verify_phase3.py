import urllib.request
import json
import sqlite3

def run_test():
    print("=== STARTING PHASE 3 END-TO-END VERIFICATION ===")
    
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
                    "name": "Phase 3 Scalp Treatment",
                    "track_id": 1,
                    "refresh_cadence": "Monthly",
                    "keywords": "scalp",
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

    # 3. Upload raw Helium-10 data to calculate baseline TAM
    # Prepare a simple mock CSV
    csv_lines = [
        "Rank,ASIN,Product Title,Brand,Price,Monthly Units,Monthly Revenue",
        "1,ASIN_X,Product X,Brand X,100,500,50000",
        "2,ASIN_Y,Product Y,Brand Y,200,100,20000"
    ]
    csv_data = "\n".join(csv_lines)
    
    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="h10_test.csv"\r\n'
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
    
    print("\n=== UPLOADING baseline HELIUM-10 DATA ===")
    try:
        with urllib.request.urlopen(req_upload) as res:
            stats = json.loads(res.read().decode())
            print(f"Uploaded successfully. Baseline Cleaned Revenue: Rs. {stats['total_revenue']}")
    except urllib.error.HTTPError as e:
        print(f"Upload failed (HTTP {e.code}): {e.read().decode()}")
        return

    # 4. Trigger CAGR and Growth search sourcing
    search_url = f"http://127.0.0.1:8000/api/categories/{category_id}/search-growth"
    req_search = urllib.request.Request(
        search_url,
        data=b"", # POST request
        headers={"Authorization": f"Bearer {token}"}
    )
    
    print("\n=== SOURCING CAGR AND GROWTH TRENDS FROM REPORTS ===")
    try:
        with urllib.request.urlopen(req_search) as res:
            snippets = json.loads(res.read().decode())
            print(f"Automated search returned {len(snippets)} snippets:")
            for s in snippets:
                print(f" - [{s['id']}] {s['source_name']}: {s['cagr_value']*100}% CAGR | URL: {s['url']}")
            
            # Select the first snippet to confirm
            selected_source_id = snippets[0]['id']
            expected_cagr = snippets[0]['cagr_value']
            print(f"Selecting report snippet ID: {selected_source_id} for confirmation (CAGR: {expected_cagr*100}%)")
    except urllib.error.HTTPError as e:
        print(f"Search failed (HTTP {e.code}): {e.read().decode()}")
        return

    # 5. Confirm the selected growth source
    confirm_url = f"http://127.0.0.1:8000/api/categories/{category_id}/confirm-growth-source/{selected_source_id}"
    req_confirm = urllib.request.Request(
        confirm_url,
        data=b"", # POST request
        headers={"Authorization": f"Bearer {token}"}
    )
    
    print("\n=== CONFIRMING AUTOMATED CAGR SOURCE ===")
    try:
        with urllib.request.urlopen(req_confirm) as res:
            tam = json.loads(res.read().decode())
            print("Confirmed growth source successfully.")
            print(f" - Active CAGR in database: {tam['active_cagr']*100}%")
            print(f" - Baseline TAM (y0): {tam['projected_y0_tam']} Cr")
            print(f" - Projected TAM Year 1: {tam['projected_y1_tam']} Cr")
            print(f" - Projected TAM Year 2: {tam['projected_y2_tam']} Cr")
            print(f" - Projected TAM Year 3: {tam['projected_y3_tam']} Cr")
            
            # Verify math
            base = tam['total_ecomm_tam']
            assert abs(tam['projected_y0_tam'] - base) < 1e-6
            assert abs(tam['projected_y1_tam'] - base * (1 + expected_cagr)) < 1e-6
            assert abs(tam['projected_y2_tam'] - base * ((1 + expected_cagr)**2)) < 1e-6
            assert abs(tam['projected_y3_tam'] - base * ((1 + expected_cagr)**3)) < 1e-6
            print(">>> AUTOMATED CAGR PROJECTIONS VERIFIED! <<<")
    except urllib.error.HTTPError as e:
        print(f"Confirm failed (HTTP {e.code}): {e.read().decode()}")
        return

    # 6. Test manual fallback growth source
    manual_url = f"http://127.0.0.1:8000/api/categories/{category_id}/manual-growth-source"
    manual_data = json.dumps({
        "cagr_value": 0.150,
        "source_name": "Analyst Internal Report",
        "url": "https://internal.gcpl.com/cagr",
        "snippet": "GCPL internal hair care research estimation."
    }).encode("utf-8")
    
    req_manual = urllib.request.Request(
        manual_url,
        data=manual_data,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"}
    )
    
    print("\n=== TESTING MANUAL SOURCING FALLBACK ===")
    try:
        with urllib.request.urlopen(req_manual) as res:
            tam = json.loads(res.read().decode())
            print("Saved manual fallback growth source successfully.")
            print(f" - Active CAGR in database: {tam['active_cagr']*100}%")
            print(f" - Projected TAM Year 1: {tam['projected_y1_tam']} Cr")
            print(f" - Projected TAM Year 3: {tam['projected_y3_tam']} Cr")
            
            # Verify math (15.0% CAGR)
            base = tam['total_ecomm_tam']
            assert tam['active_cagr'] == 0.150
            assert abs(tam['projected_y1_tam'] - base * 1.15) < 1e-6
            assert abs(tam['projected_y3_tam'] - base * (1.15**3)) < 1e-6
            print(">>> MANUAL FALLBACK CAGR PROJECTIONS VERIFIED! <<<")
    except urllib.error.HTTPError as e:
        print(f"Manual fallback failed (HTTP {e.code}): {e.read().decode()}")
        return

    # 7. Test manual E-Commerce TAM Override
    tam_url = f"http://127.0.0.1:8000/api/categories/{category_id}/tam"
    override_data = json.dumps({
        "is_override": True,
        "override_tam": 10.5
    }).encode("utf-8")
    
    req_override = urllib.request.Request(
        tam_url,
        data=override_data,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        method="PUT"
    )
    
    print("\n=== TESTING E-COMMERCE TAM OVERRIDE ===")
    try:
        with urllib.request.urlopen(req_override) as res:
            tam = json.loads(res.read().decode())
            print("Applied manual TAM override successfully.")
            print(f" - Is overridden: {tam['is_override']}")
            print(f" - Override TAM: {tam['override_tam']} Cr")
            print(f" - Year 0 TAM: {tam['projected_y0_tam']} Cr")
            print(f" - Projected Year 1 TAM (15.0% CAGR on 10.5 Cr baseline): {tam['projected_y1_tam']} Cr")
            print(f" - Projected Year 3 TAM (15.0% CAGR on 10.5 Cr baseline): {tam['projected_y3_tam']} Cr")
            
            # Verify math (10.5 Cr base at 15.0% CAGR)
            assert tam['is_override'] is True
            assert tam['override_tam'] == 10.5
            assert tam['projected_y0_tam'] == 10.5
            assert abs(tam['projected_y1_tam'] - 10.5 * 1.15) < 1e-6
            assert abs(tam['projected_y3_tam'] - 10.5 * (1.15**3)) < 1e-6
            print(">>> OVERRIDDEN TAM PROJECTIONS VERIFIED! <<<")
    except urllib.error.HTTPError as e:
        print(f"Override failed (HTTP {e.code}): {e.read().decode()}")
        return

    # 8. Test Analyst Continuation Decision saving
    continuation_data = json.dumps({
        "analyst_continuation": "continue"
    }).encode("utf-8")
    
    req_continue = urllib.request.Request(
        tam_url,
        data=continuation_data,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        method="PUT"
    )
    
    print("\n=== SAVING ANALYST CONTINUATION DECISION ===")
    try:
        with urllib.request.urlopen(req_continue) as res:
            tam = json.loads(res.read().decode())
            print(f"Continuation Decision saved: {tam['analyst_continuation']}")
            assert tam['analyst_continuation'] == "continue"
            print(">>> CONTINUATION CHOICE PERSISTENCE VERIFIED! <<<")
    except urllib.error.HTTPError as e:
        print(f"Continuation failed (HTTP {e.code}): {e.read().decode()}")
        return

    # 9. Query sqlite directly to verify growth_sources provenance record
    print("\n=== VERIFYING PROVENANCE DATABASE RECORD VIA RAW SQL ===")
    try:
        conn = sqlite3.connect("whitespace.db")
        cursor = conn.cursor()
        
        # Get all records for category
        cursor.execute("SELECT id, source_name, url, snippet, cagr_value, source_type, is_confirmed, confirmed_by, created_at FROM growth_sources WHERE category_id = ?", (category_id,))
        records = cursor.fetchall()
        
        print(f"Total growth source records found: {len(records)}")
        for r in records:
            print(f" Source: ID={r[0]}, Name='{r[1]}', SourcedType={r[5]}, CAGR={r[4]*100}%, Confirmed={r[6]}, ConfirmedBy='{r[7]}', URL='{r[2]}'")
            
        # Ensure we have at least the confirmed manual one and the automated ones
        assert len(records) > 0
        confirmed_source = [r for r in records if r[6] == 1]
        assert len(confirmed_source) > 0
        print(f"\nCONFIRMED PROVENANCE DETAILS:")
        print(f" - Source Name: {confirmed_source[0][1]}")
        print(f" - CAGR: {confirmed_source[0][4]*100}%")
        print(f" - URL: {confirmed_source[0][2]}")
        print(f" - Snippet/Notes: {confirmed_source[0][3]}")
        print(f" - Sourced-vs-Manual: {confirmed_source[0][5]}")
        print(f" - Confirmed By: {confirmed_source[0][7]}")
        print(f" - Confirmation Date/Time: {confirmed_source[0][8]}")
        
        conn.close()
        print("\n=== ALL TEST CHECKS PASSED SUCCESSFULLY! ===")
    except Exception as e:
        print(f"Database query failed: {e}")

if __name__ == "__main__":
    run_test()
