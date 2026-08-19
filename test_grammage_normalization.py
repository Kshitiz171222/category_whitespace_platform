import csv
import io
from database import SessionLocal
import models
from gobblecube_service import parse_gobblecube_file
from whitespace_engine import extract_attributes_for_category, generate_buckets, compute_whitespace_findings
from grammage_normalizer import normalize_grammage

print("=" * 70)
print("TESTING PHASE 5 DEDICATED GRAMMAGE NORMALIZATION & BUCKETING")
print("=" * 70)

# Step 1: Unit Test the Grammage Normalizer directly
test_cases = [
    ("236 ml", "Nivea Body Wash 236 ml"),
    ("1 ltr", "Dove Shower Gel 1 ltr refill"),
    ("3 x 250 ml", "Fiama Body Wash 3 x 250 ml Combo Pack"),
    ("2x500g", "Pears Soap 2x500g Value Pack"),
    ("N/A", "Super Gentle Skin Cleanser"),
]

print("\n1. DIRECT NORMALIZATION UNIT TESTS:")
print("-" * 70)
for raw, title in test_cases:
    res = normalize_grammage(raw_value=raw, title=title)
    print(f"RAW: '{raw}' | TITLE: '{title}'")
    print(f"   -> total_grammage_standard_unit : {res['total_grammage_standard_unit']}")
    print(f"   -> standard_unit                : {res['standard_unit']}")
    print(f"   -> pack_count                   : {res['pack_count']}")
    print(f"   -> status                       : {res['grammage_parse_status']}")
    print("-" * 70)

# Create DB tables
from database import engine
models.Base.metadata.create_all(bind=engine)

db = SessionLocal()

# Ensure test category exists
cat = db.query(models.Category).filter(models.Category.name == "Test Grammage Category").first()
if not cat:
    track = db.query(models.CategoryTrack).first()
    if not track:
        track = models.CategoryTrack(name="Personal Care", code="PC")
        db.add(track)
        db.commit()
        db.refresh(track)
    cat = models.Category(name="Test Grammage Category", track_id=track.id)
    db.add(cat)
    db.commit()
    db.refresh(cat)

csv_data = """Product Name,Brand,Platform,MRP,Offtake,Grammage,Pack Size
Nivea Bodywash 236 ml,Nivea,Blinkit,250,500000,236 ml,Single
Dove Shower Gel 1 ltr,Dove,Zepto,450,1200000,1 ltr,1 L
Fiama Bodywash 3 x 250 ml,Fiama,Instamart,350,850000,3 x 250 ml,Pack of 3
Mystery Gentle Cleanser,Generic,Blinkit,150,200000,N/A,Single
"""

csv_bytes = csv_data.encode('utf-8')

parse_res = parse_gobblecube_file(
    file_content=csv_bytes,
    filename="test_gobblecube_export.csv",
    category_id=cat.id,
    column_mapping={},
    db=db
)

print("\n2. GOBBLECUBE FILE INGESTION PARSE RESULT:")
print(parse_res)

# Retrieve ingested SKUs from Database
skus = db.query(models.QCommCleanedSkuData).filter(
    models.QCommCleanedSkuData.category_id == cat.id
).all()

print("\n3. STORED DATABASE FIELDS PER SKU:")
print("-" * 70)
for sku in skus:
    print(f"TITLE  : {sku.title}")
    print(f"  -> total_grammage_standard_unit : {sku.total_grammage_standard_unit}")
    print(f"  -> standard_unit                : {sku.standard_unit}")
    print(f"  -> pack_count                   : {sku.pack_count}")
    print(f"  -> status                       : {sku.grammage_parse_status}")
    print("-" * 70)

# Step 3: Run Downstream Attribute Extraction, Bucketing & Whitespace Computation
tagged_cnt = extract_attributes_for_category(cat.id, db)
buckets = generate_buckets(cat.id, strategy="quantile", num_buckets=3, db=db)
findings_res = compute_whitespace_findings(
    category_id=cat.id,
    min_sales_threshold=1.0,
    gcpl_max_presence=0.05,
    gcpl_brands_str="GCPL,Godrej",
    db=db
)

print("\n4. DOWNSTREAM BUCKETS & WHITESPACE RESULTS:")
print(f"Tagged SKUs count : {tagged_cnt}")
print(f"Grammage Buckets   : {[b.bucket_name for b in buckets if b.dimension == 'grammage']}")
print(f"Whitespace Findings: Total Clusters = {findings_res['total_clusters']}, Whitespace Count = {findings_res['whitespace_count']}")

findings = db.query(models.WhitespaceFinding).filter(models.WhitespaceFinding.category_id == cat.id).all()
print("\nCLUSTER FINDINGS:")
for f in findings:
    pb_str = str(f.price_bucket).replace('\u20b9', 'Rs. ')
    gb_str = str(f.grammage_bucket).replace('\u20b9', 'Rs. ')
    print(f"   Format={f.format} | Price={pb_str} | Grammage={gb_str} | Pack={f.pack_type_bucket} | Sales=Rs. {f.total_market_sales:,.0f} | WS={f.is_whitespace}")

db.close()
print("=" * 70)
