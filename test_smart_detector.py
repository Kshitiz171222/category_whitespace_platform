import openpyxl
import csv
import io
from database import SessionLocal
import models
from grammage_normalizer import normalize_grammage

def smart_detect_and_fix():
    db = SessionLocal()
    
    # Fetch uploaded Amazon SKUs
    skus = db.query(models.AmazonCleanedSkuData).all()
    print(f"Total current Amazon SKUs in DB: {len(skus)}")
    print(f"Current titles sample: {[s.title for s in skus[:10]]}")
    
    db.close()

smart_detect_and_fix()
