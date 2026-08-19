import re
from collections import defaultdict
from sqlalchemy.orm import Session
import models

# --- MASTER GCPL CORPORATE PORTFOLIO DICTIONARY ---
# Covers GCPL sub-brands across all categories: Personal Care, Home Care, Hair Care, Hygiene, Household Insecticides, etc.
MASTER_GCPL_BRANDS = [
    "godrej", "cinthol", "protekt", "magic", "goodknight", "good knight",
    "hit", "stella", "ezee", "nupur", "abha", "expert", "godrej expert",
    "bblunt", "b-blunt", "b blunt", "park avenue", "kamasutra", "kama sutra",
    "fairglow", "fair glow", "no.1", "godrej no 1", "godrej no.1", "renew", "issue",
    "inecto", "soft & gentle", "aer", "godrej aer", "moti", "vrrit", "gcpl"
]

def is_gcpl_brand(brand: str, title: str, user_keywords: list = None) -> bool:
    brand_str = str(brand or '').strip().lower()
    title_str = str(title or '').strip().lower()
    
    if user_keywords:
        for kw in user_keywords:
            k = kw.strip().lower()
            if k and (k in brand_str or re.search(r'\b' + re.escape(k) + r'\b', title_str)):
                return True

    for master_b in MASTER_GCPL_BRANDS:
        if master_b in brand_str or re.search(r'\b' + re.escape(master_b) + r'\b', title_str):
            return True

    return False

# --- DEFAULT TAXONOMY DICTIONARIES ---
DEFAULT_TAXONOMY = {
    "format": {
        "serum": "Serum", "oil": "Oil", "shampoo": "Shampoo", "conditioner": "Conditioner",
        "cream": "Cream", "lotion": "Lotion", "gel": "Gel", "spray": "Spray",
        "mask": "Mask", "balm": "Balm", "mousse": "Mousse", "foam": "Foam",
        "soap": "Soap", "bar": "Bar", "wash": "Wash", "scrub": "Scrub",
        "tonic": "Tonic", "mist": "Mist", "powder": "Powder", "paste": "Paste",
        "wax": "Wax", "pomade": "Pomade", "drops": "Drops",
    },
    "ingredient": {
        "rosemary": "Rosemary", "niacinamide": "Niacinamide", "salicylic acid": "Salicylic Acid",
        "tea tree": "Tea Tree", "caffeine": "Caffeine", "biotin": "Biotin",
        "hyaluronic acid": "Hyaluronic Acid", "retinol": "Retinol", "vitamin c": "Vitamin C",
        "vitamin e": "Vitamin E", "argan": "Argan", "coconut": "Coconut",
        "keratin": "Keratin", "collagen": "Collagen", "aloe vera": "Aloe Vera",
        "charcoal": "Charcoal", "turmeric": "Turmeric", "onion": "Onion",
        "bhringraj": "Bhringraj", "amla": "Amla", "glycolic acid": "Glycolic Acid",
        "rice water": "Rice Water", "castor": "Castor", "jojoba": "Jojoba",
        "shea butter": "Shea Butter", "zinc": "Zinc", "sulphur": "Sulphur",
    },
    "fragrance": {
        "lavender": "Lavender", "citrus": "Citrus", "mint": "Mint", "rose": "Rose",
        "jasmine": "Jasmine", "sandalwood": "Sandalwood", "vanilla": "Vanilla",
        "eucalyptus": "Eucalyptus", "lemon": "Lemon", "orange": "Orange",
        "peppermint": "Peppermint",
        "unscented": "Unscented", "fragrance free": "Unscented", "no fragrance": "Unscented",
    },
    "pack_type": {
        "combo": "Multipack", "pack of 2": "Double Pack", "pack of 3": "Multipack",
        "pack of 4": "Multipack", "pack of 5": "Multipack", "pack of 6": "Multipack",
        "twin pack": "Double Pack", "dual pack": "Double Pack", "set of 2": "Double Pack",
        "set of 3": "Multipack", "family pack": "Multipack", "value pack": "Multipack",
        "travel size": "Travel", "mini": "Travel", "trial": "Travel",
        "jumbo": "Jumbo", "mega": "Jumbo", "xl": "Jumbo",
    }
}


def _build_taxonomy(category_id: int, db: Session) -> dict:
    """Merge default taxonomy with analyst-added entries from the database."""
    taxonomy = {k: dict(v) for k, v in DEFAULT_TAXONOMY.items()}

    db_entries = db.query(models.AttributeTaxonomy).filter(
        (models.AttributeTaxonomy.category_id == None) |
        (models.AttributeTaxonomy.category_id == category_id)
    ).all()

    for entry in db_entries:
        if entry.attribute_type not in taxonomy:
            taxonomy[entry.attribute_type] = {}
        taxonomy[entry.attribute_type][entry.keyword.lower()] = entry.canonical_value

    return taxonomy


def extract_attributes_for_category(category_id: int, db: Session) -> int:
    """Runs attribute extraction across all Amazon and Q-comm SKUs for a category."""
    taxonomy = _build_taxonomy(category_id, db)

    # Clear old tags
    db.query(models.SkuAttributeTag).filter(
        models.SkuAttributeTag.category_id == category_id
    ).delete()
    db.flush()

    tags = []

    # Process Amazon SKUs
    amazon_skus = db.query(models.AmazonCleanedSkuData).filter(
        models.AmazonCleanedSkuData.category_id == category_id
    ).all()

    for sku in amazon_skus:
        tag = _tag_sku(
            category_id=category_id,
            sku_source='amazon',
            sku_id=sku.id,
            title=sku.title,
            brand=sku.brand,
            price=sku.price,
            sales_revenue=sku.revenue,
            total_grammage_std=sku.total_grammage_standard_unit,
            standard_unit=sku.standard_unit,
            pack_count=sku.pack_count or 1,
            grammage_status=sku.grammage_parse_status or 'unparsed',
            taxonomy=taxonomy
        )
        tags.append(tag)

    # Process Q-comm SKUs
    qcomm_skus = db.query(models.QCommCleanedSkuData).filter(
        models.QCommCleanedSkuData.category_id == category_id
    ).all()

    for sku in qcomm_skus:
        tag = _tag_sku(
            category_id=category_id,
            sku_source='qcomm',
            sku_id=sku.id,
            title=sku.title,
            brand=sku.brand,
            price=sku.price,
            sales_revenue=sku.offtake,
            total_grammage_std=sku.total_grammage_standard_unit,
            standard_unit=sku.standard_unit,
            pack_count=sku.pack_count or 1,
            grammage_status=sku.grammage_parse_status or 'unparsed',
            taxonomy=taxonomy
        )
        tags.append(tag)

    db.bulk_save_objects(tags)
    db.commit()
    return len(tags)


def _tag_sku(category_id, sku_source, sku_id, title, brand, price, sales_revenue,
             total_grammage_std, standard_unit, pack_count, grammage_status, taxonomy):
    """Extract attributes from a single SKU using normalized fields and taxonomy matching."""
    title_lower = title.lower()

    detected_format = 'Other'
    detected_ingredient = 'Other'
    detected_fragrance = 'Unscented'

    # Pack type classification from structured pack_count
    if pack_count > 1:
        detected_pack_type = 'Multipack' if pack_count > 2 else 'Double Pack'
    else:
        detected_pack_type = 'Single'

    for kw, canonical in taxonomy.get('format', {}).items():
        if kw in title_lower:
            detected_format = canonical
            break

    for kw, canonical in taxonomy.get('ingredient', {}).items():
        if kw in title_lower:
            detected_ingredient = canonical
            break

    for kw, canonical in taxonomy.get('fragrance', {}).items():
        if kw in title_lower:
            detected_fragrance = canonical
            break

    # Fallback to taxonomy if title specifies pack type explicitly and pack_count was 1
    if detected_pack_type == 'Single':
        for kw, canonical in taxonomy.get('pack_type', {}).items():
            if kw in title_lower:
                detected_pack_type = canonical
                break

    return models.SkuAttributeTag(
        category_id=category_id,
        sku_source=sku_source,
        sku_id=sku_id,
        title=title,
        brand=brand,
        format=detected_format,
        ingredient=detected_ingredient,
        fragrance=detected_fragrance,
        pack_type=detected_pack_type,
        grammage=total_grammage_std or 0.0,
        total_grammage_standard_unit=total_grammage_std,
        standard_unit=standard_unit,
        pack_count=pack_count,
        grammage_parse_status=grammage_status,
        price=price,
        sales_revenue=sales_revenue
    )


def generate_buckets(category_id: int, strategy: str, num_buckets: int, db: Session) -> list:
    """Generates price and grammage buckets from tagged SKU data (excluding unparsed grammages)."""
    db.query(models.BucketDefinition).filter(
        models.BucketDefinition.category_id == category_id
    ).delete()
    db.flush()

    tags = db.query(models.SkuAttributeTag).filter(
        models.SkuAttributeTag.category_id == category_id
    ).all()

    if not tags:
        return []

    prices = sorted([t.price for t in tags if t.price > 0])
    
    # Exclude unparsed grammages from bucket boundary calculation
    valid_grammage_tags = [
        t for t in tags 
        if t.grammage_parse_status == 'parsed' and t.total_grammage_standard_unit and t.total_grammage_standard_unit > 0
    ]
    grammages = sorted([t.total_grammage_standard_unit for t in valid_grammage_tags])

    buckets = []

    if prices:
        price_bounds = _compute_boundaries(prices, strategy, num_buckets)
        for lo, hi in price_bounds:
            buckets.append(models.BucketDefinition(
                category_id=category_id, dimension='price', strategy=strategy,
                bucket_name=f'\u20b9{lo:.0f}\u2013\u20b9{hi:.0f}', min_val=lo, max_val=hi
            ))

    if grammages:
        unit_label = valid_grammage_tags[0].standard_unit if valid_grammage_tags and valid_grammage_tags[0].standard_unit else "g/ml"
        gram_bounds = _compute_boundaries(grammages, strategy, num_buckets)
        for lo, hi in gram_bounds:
            buckets.append(models.BucketDefinition(
                category_id=category_id, dimension='grammage', strategy=strategy,
                bucket_name=f'{lo:.0f} {unit_label}\u2013{hi:.0f} {unit_label}', min_val=lo, max_val=hi
            ))

    db.bulk_save_objects(buckets)
    db.commit()
    return buckets


def _compute_boundaries(values: list, strategy: str, num_buckets: int) -> list:
    """Compute bucket boundaries using equal-width or quantile strategy."""
    if not values:
        return []

    n = min(num_buckets, len(set(values)))
    if n <= 0:
        return [(min(values), max(values))]

    if strategy == 'equal_width':
        lo = min(values)
        hi = max(values)
        step = (hi - lo) / n
        if step == 0:
            return [(lo, hi)]
        bounds = []
        for i in range(n):
            blo = lo + i * step
            bhi = lo + (i + 1) * step if i < n - 1 else hi
            bounds.append((round(blo, 2), round(bhi, 2)))
        return bounds
    else:  # quantile
        bounds = []
        chunk_size = len(values) / n
        for i in range(n):
            start_idx = int(i * chunk_size)
            end_idx = int((i + 1) * chunk_size) - 1 if i < n - 1 else len(values) - 1
            bounds.append((values[start_idx], values[end_idx]))
        return bounds


def _assign_bucket(value: float, buckets: list) -> str:
    """Assign a value to the matching bucket name."""
    if value is None:
        return 'Unparsed / Excluded'
    for b in buckets:
        if b.min_val <= value <= b.max_val:
            return b.bucket_name
    if buckets:
        if value < buckets[0].min_val:
            return buckets[0].bucket_name
        return buckets[-1].bucket_name
    return 'Unclassified'


def compute_whitespace_findings(category_id: int, min_sales_threshold: float,
                                 gcpl_max_presence: float, gcpl_brands_str: str,
                                 db: Session) -> dict:
    """Computes whitespace findings by aggregating sales across attribute/bucket clusters."""
    db.query(models.WhitespaceFinding).filter(
        models.WhitespaceFinding.category_id == category_id
    ).delete()
    db.flush()

    price_buckets = db.query(models.BucketDefinition).filter(
        models.BucketDefinition.category_id == category_id,
        models.BucketDefinition.dimension == 'price'
    ).order_by(models.BucketDefinition.min_val).all()

    grammage_buckets = db.query(models.BucketDefinition).filter(
        models.BucketDefinition.category_id == category_id,
        models.BucketDefinition.dimension == 'grammage'
    ).order_by(models.BucketDefinition.min_val).all()

    tags = db.query(models.SkuAttributeTag).filter(
        models.SkuAttributeTag.category_id == category_id
    ).all()

    if not tags:
        return {'total_clusters': 0, 'whitespace_count': 0, 'total_whitespace_revenue': 0.0}

    gcpl_brands = [b.strip().lower() for b in gcpl_brands_str.split(',') if b.strip()]

    clusters = defaultdict(lambda: {'total': 0.0, 'amazon': 0.0, 'qcomm': 0.0, 'gcpl': 0.0})

    for tag in tags:
        pb = _assign_bucket(tag.price, price_buckets) if price_buckets else 'All Prices'
        
        # Explicit handling: Exclude unparsed grammages from grammage bucketing
        if tag.grammage_parse_status == 'unparsed' or tag.total_grammage_standard_unit is None:
            gb = 'Unparsed Grammage'
        else:
            gb = _assign_bucket(tag.total_grammage_standard_unit, grammage_buckets) if grammage_buckets else 'All Grammages'

        key = (tag.format, tag.ingredient, tag.fragrance, pb, gb, tag.pack_type)

        clusters[key]['total'] += tag.sales_revenue
        if tag.sku_source == 'amazon':
            clusters[key]['amazon'] += tag.sales_revenue
        else:
            clusters[key]['qcomm'] += tag.sales_revenue

        if is_gcpl_brand(tag.brand, tag.title, gcpl_brands):
            clusters[key]['gcpl'] += tag.sales_revenue

    threshold = min_sales_threshold * 100000  # lakhs to rupees

    findings = []
    for key, sales in clusters.items():
        fmt, ing, frag, pb, gb, pt = key
        total = sales['total']
        gcpl_share = sales['gcpl'] / total if total > 0 else 0.0

        is_ws = (total >= threshold) and (gcpl_share <= gcpl_max_presence)

        finding = models.WhitespaceFinding(
            category_id=category_id, format=fmt, ingredient=ing, fragrance=frag,
            price_bucket=pb, grammage_bucket=gb, pack_type_bucket=pt,
            total_market_sales=total, amazon_sales=sales['amazon'],
            qcomm_sales=sales['qcomm'], gcpl_sales=sales['gcpl'],
            gcpl_presence_share=round(gcpl_share, 4), is_whitespace=is_ws,
            rank_by_size=0
        )
        findings.append(finding)

    findings.sort(key=lambda f: f.total_market_sales, reverse=True)
    for i, f in enumerate(findings):
        f.rank_by_size = i + 1

    db.bulk_save_objects(findings)
    db.commit()

    ws_findings = [f for f in findings if f.is_whitespace]
    return {
        'total_clusters': len(findings),
        'whitespace_count': len(ws_findings),
        'total_whitespace_revenue': sum(f.total_market_sales for f in ws_findings)
    }


def seed_default_taxonomy(db: Session):
    """Seeds the attribute_taxonomies table with defaults if empty."""
    existing = db.query(models.AttributeTaxonomy).count()
    if existing > 0:
        return

    entries = []
    for attr_type, mappings in DEFAULT_TAXONOMY.items():
        for keyword, canonical in mappings.items():
            entries.append(models.AttributeTaxonomy(
                category_id=None, attribute_type=attr_type,
                keyword=keyword, canonical_value=canonical
            ))
    db.bulk_save_objects(entries)
    db.commit()
    print(f"Seeded {len(entries)} default taxonomy entries.")
    