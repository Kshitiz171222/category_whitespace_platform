import io
import csv
import re
import openpyxl
from sqlalchemy.orm import Session
import models
from grammage_normalizer import normalize_grammage


def parse_gobblecube_file(file_content: bytes, filename: str, category_id: int,
                          column_mapping: dict, db: Session) -> dict:
    """
    Parses a GobbleCube export file (CSV or XLSX) using configurable column mapping.
    Cleans, normalizes, and stores Quick-Commerce SKU data with dedicated grammage normalization.
    """
    defaults = {
        'title': 'Product Name',
        'brand': 'Brand',
        'platform': 'Platform',
        'price': 'MRP',
        'offtake': 'Offtake',
        'grammage': 'Grammage',
        'pack_metadata': 'Pack Size'
    }
    mapping = {**defaults, **column_mapping}

    rows = []

    if filename.endswith('.xlsx') or filename.endswith('.xls'):
        wb = openpyxl.load_workbook(io.BytesIO(file_content), read_only=True, data_only=True)
        ws = wb.active
        headers = [str(c.value or '').strip() for c in next(ws.iter_rows(min_row=1, max_row=1))]
        for row in ws.iter_rows(min_row=2, values_only=True):
            row_dict = {headers[i]: row[i] for i in range(min(len(headers), len(row)))}
            rows.append(row_dict)
        wb.close()
    else:
        text = file_content.decode('utf-8', errors='replace')
        reader = csv.DictReader(io.StringIO(text))
        for row in reader:
            rows.append(row)

    raw_count = len(rows)

    # Fuzzy column name matching
    if rows:
        available_cols = list(rows[0].keys())
        resolved = {}
        for key, expected_col in mapping.items():
            if expected_col in available_cols:
                resolved[key] = expected_col
            else:
                matched = None
                for ac in available_cols:
                    if expected_col.lower() in ac.lower() or ac.lower() in expected_col.lower():
                        matched = ac
                        break
                resolved[key] = matched
        mapping = resolved

    # Delete old data for this category
    old_uploads = db.query(models.GobbleCubeUpload).filter(
        models.GobbleCubeUpload.category_id == category_id
    ).all()
    for old in old_uploads:
        db.delete(old)
    db.flush()

    # Create upload record
    upload = models.GobbleCubeUpload(
        category_id=category_id,
        filename=filename,
        platform='Combined',
        raw_count=raw_count
    )
    db.add(upload)
    db.flush()

    cleaned_skus = []
    total_offtake = 0.0
    unparsed_grammage_count = 0

    for row in rows:
        title = str(row.get(mapping.get('title', ''), '') or '').strip()
        if not title or title.lower() in ('n/a', 'nan', 'none', ''):
            continue

        brand = str(row.get(mapping.get('brand', ''), '') or '').strip()
        platform = str(row.get(mapping.get('platform', ''), 'Unknown') or 'Unknown').strip()

        price_raw = row.get(mapping.get('price', ''), 0)
        try:
            price = float(str(price_raw).replace(',', '').replace('\u20b9', '').strip())
        except:
            price = 0.0

        offtake_raw = row.get(mapping.get('offtake', ''), 0)
        try:
            offtake = float(str(offtake_raw).replace(',', '').strip())
        except:
            offtake = 0.0

        if offtake <= 0:
            continue

        raw_grammage_val = row.get(mapping.get('grammage', ''), '')
        pack_metadata = str(row.get(mapping.get('pack_metadata', ''), '') or '').strip()

        # Run Dedicated Grammage Normalization
        norm = normalize_grammage(raw_value=raw_grammage_val, title=f"{title} {pack_metadata}")

        if norm["grammage_parse_status"] == "unparsed":
            unparsed_grammage_count += 1

        sku = models.QCommCleanedSkuData(
            upload_id=upload.id,
            category_id=category_id,
            title=title,
            brand=brand if brand else None,
            platform=platform,
            price=price,
            offtake=offtake,
            grammage=norm["total_grammage_standard_unit"] or 0.0,
            total_grammage_standard_unit=norm["total_grammage_standard_unit"],
            standard_unit=norm["standard_unit"],
            pack_count=norm["pack_count"],
            grammage_parse_status=norm["grammage_parse_status"],
            pack_metadata=pack_metadata if pack_metadata else None
        )
        cleaned_skus.append(sku)
        total_offtake += offtake

    db.bulk_save_objects(cleaned_skus)
    upload.cleaned_count = len(cleaned_skus)
    upload.total_offtake = total_offtake
    upload.unparsed_grammage_count = unparsed_grammage_count
    db.commit()

    return {
        'upload_id': upload.id,
        'filename': filename,
        'raw_count': raw_count,
        'cleaned_count': len(cleaned_skus),
        'total_offtake': total_offtake,
        'unparsed_grammage_count': unparsed_grammage_count
    }
