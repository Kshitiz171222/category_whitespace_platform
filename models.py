import datetime
from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Boolean, Float
from sqlalchemy.orm import relationship
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)  # "analyst" or "approver"
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class CategoryTrack(Base):
    __tablename__ = "category_tracks"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)         # e.g., "Track A — Existing Category", "Track B — New Category"
    code = Column(String(10), unique=True, nullable=False) # "track_a" or "track_b"
    description = Column(Text, nullable=True)

    categories = relationship("Category", back_populates="track")

class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    track_id = Column(Integer, ForeignKey("category_tracks.id"), nullable=False)
    keywords = Column(Text, nullable=True)             # Comma-separated keywords for Reddit/General
    trend_keywords = Column(Text, nullable=True)       # Dedicated comma-separated keywords for Google Trends
    geography = Column(String(100), nullable=True)
    refresh_cadence = Column(String(50), nullable=True) # "Weekly", "Monthly", "Quarterly"
    category_type = Column(String(50), default="mass_personal_care") # "home_care", "fabric_care", "insecticides", "mass_personal_care", "bpc", "baby_care"
    path_type = Column(String(10), default="path_b") # "path_a" (GCPL already plays) or "path_b" (New category)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    track = relationship("CategoryTrack", back_populates="categories")

class SystemSetting(Base):
    __tablename__ = "system_settings"

    key = Column(String(50), primary_key=True, index=True)
    value = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

class Helium10Upload(Base):
    __tablename__ = "helium10_uploads"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    raw_count = Column(Integer, default=0)
    filtered_count = Column(Integer, default=0)
    duplicate_count = Column(Integer, default=0)
    cleaned_count = Column(Integer, default=0)
    total_revenue = Column(Float, default=0.0) # Cleaned monthly revenue sum
    unparsed_grammage_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    cleaned_skus = relationship("AmazonCleanedSkuData", back_populates="upload", cascade="all, delete-orphan")

class AmazonCleanedSkuData(Base):
    __tablename__ = "amazon_cleaned_sku_data"

    id = Column(Integer, primary_key=True, index=True)
    upload_id = Column(Integer, ForeignKey("helium10_uploads.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    asin = Column(String(50), index=True, nullable=False)
    title = Column(Text, nullable=False)
    brand = Column(String(100), nullable=True)
    price = Column(Float, default=0.0)
    units_sold = Column(Integer, default=0)
    revenue = Column(Float, default=0.0)
    total_grammage_standard_unit = Column(Float, nullable=True)
    standard_unit = Column(String(20), nullable=True)
    pack_count = Column(Integer, default=1)
    grammage_parse_status = Column(String(20), default="unparsed")

    # Relationships
    upload = relationship("Helium10Upload", back_populates="cleaned_skus")

class TamCalculation(Base):
    __tablename__ = "tam_calculations"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), unique=True, nullable=False)
    amazon_tam = Column(Float, default=0.0)
    flipkart_multiplier = Column(Float, default=0.50)
    flipkart_tam = Column(Float, default=0.0)
    marketplace_tam = Column(Float, default=0.0)
    blinkit_tam = Column(Float, default=0.0)
    qcomm_multiplier = Column(Float, default=2.0)
    qcomm_tam = Column(Float, default=0.0)
    total_ecomm_tam = Column(Float, default=0.0)
    
    # Phase 3 Fields
    is_override = Column(Boolean, default=False)
    override_tam = Column(Float, default=0.0)
    active_cagr = Column(Float, default=0.0)
    projected_y0_tam = Column(Float, default=0.0)
    projected_y1_tam = Column(Float, default=0.0)
    projected_y2_tam = Column(Float, default=0.0)
    projected_y3_tam = Column(Float, default=0.0)
    
    # GCPL Business Baseline & Projections
    gcpl_ecomm_revenue = Column(Float, default=0.0)  # Current GCPL E-Commerce revenue in Rs. Cr
    projected_gcpl_y0 = Column(Float, default=0.0)
    projected_gcpl_y1 = Column(Float, default=0.0)
    projected_gcpl_y2 = Column(Float, default=0.0)
    projected_gcpl_y3 = Column(Float, default=0.0)
    
    analyst_continuation = Column(String(50), nullable=True) # "continue" or "stop"
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class GrowthSource(Base):
    __tablename__ = "growth_sources"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    source_name = Column(String(100), nullable=False)
    url = Column(String(255), nullable=True)
    snippet = Column(Text, nullable=True)
    cagr_value = Column(Float, default=0.0)
    source_type = Column(String(50), default="automated")  # "automated" or "manual"
    is_confirmed = Column(Boolean, default=False)
    confirmed_by = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    category = relationship("Category")

class GoogleTrendsData(Base):
    __tablename__ = "google_trends_data"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    keyword = Column(String(100), nullable=False) # "combined" or specific keyword
    date = Column(String(50), nullable=False) # "YYYY-MM-DD"
    search_index = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    category = relationship("Category")

class RedditPost(Base):
    __tablename__ = "reddit_posts"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    post_id = Column(String(100), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    body = Column(Text, nullable=True)
    url = Column(String(255), nullable=True)
    score = Column(Integer, default=0)
    comment_count = Column(Integer, default=0)
    posted_at = Column(DateTime, nullable=False)
    sentiment_score = Column(Float, default=0.0)
    sentiment_label = Column(String(50), default="neutral")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    category = relationship("Category")
    themes = relationship("RedditTheme", back_populates="post", cascade="all, delete-orphan")

class RedditTheme(Base):
    __tablename__ = "reddit_themes"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("reddit_posts.id"), nullable=False)
    theme_type = Column(String(50), nullable=False) # "ingredient", "format", "fragrance", "complaint"
    theme_name = Column(String(100), nullable=False) # e.g. "rosemary", "greasy"
    sentiment_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    post = relationship("RedditPost", back_populates="themes")

class GobbleCubeUpload(Base):
    __tablename__ = "gobblecube_uploads"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    platform = Column(String(50), default="Combined")
    raw_count = Column(Integer, default=0)
    cleaned_count = Column(Integer, default=0)
    total_offtake = Column(Float, default=0.0)
    unparsed_grammage_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    cleaned_skus = relationship("QCommCleanedSkuData", back_populates="upload", cascade="all, delete-orphan")

class QCommCleanedSkuData(Base):
    __tablename__ = "qcomm_cleaned_sku_data"

    id = Column(Integer, primary_key=True, index=True)
    upload_id = Column(Integer, ForeignKey("gobblecube_uploads.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    title = Column(Text, nullable=False)
    brand = Column(String(100), nullable=True)
    platform = Column(String(50), default="Blinkit")
    price = Column(Float, default=0.0)
    offtake = Column(Float, default=0.0)
    grammage = Column(Float, default=0.0)
    total_grammage_standard_unit = Column(Float, nullable=True)
    standard_unit = Column(String(20), nullable=True)
    pack_count = Column(Integer, default=1)
    grammage_parse_status = Column(String(20), default="unparsed")
    pack_metadata = Column(String(100), nullable=True)

    upload = relationship("GobbleCubeUpload", back_populates="cleaned_skus")

class AttributeTaxonomy(Base):
    __tablename__ = "attribute_taxonomies"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True) # Null for global
    attribute_type = Column(String(50), nullable=False) # "format", "ingredient", "fragrance", "pack_type"
    keyword = Column(String(100), nullable=False)
    canonical_value = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class SkuAttributeTag(Base):
    __tablename__ = "sku_attribute_tags"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    sku_source = Column(String(20), nullable=False) # "amazon" or "qcomm"
    sku_id = Column(Integer, nullable=False)
    title = Column(Text, nullable=False)
    brand = Column(String(100), nullable=True)
    format = Column(String(50), nullable=False, default="Other")
    ingredient = Column(String(50), nullable=False, default="Other")
    fragrance = Column(String(50), nullable=False, default="Unscented")
    pack_type = Column(String(50), nullable=False, default="Single")
    grammage = Column(Float, default=0.0)
    total_grammage_standard_unit = Column(Float, nullable=True)
    standard_unit = Column(String(20), nullable=True)
    pack_count = Column(Integer, default=1)
    grammage_parse_status = Column(String(20), default="unparsed")
    price = Column(Float, default=0.0)
    sales_revenue = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class BucketDefinition(Base):
    __tablename__ = "bucket_definitions"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    dimension = Column(String(50), nullable=False) # "price", "grammage", "pack_type"
    strategy = Column(String(50), default="quantile") # "equal_width" or "quantile"
    bucket_name = Column(String(100), nullable=False)
    min_val = Column(Float, default=0.0)
    max_val = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class WhitespaceFinding(Base):
    __tablename__ = "whitespace_findings"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    format = Column(String(50), nullable=False)
    ingredient = Column(String(50), nullable=False)
    fragrance = Column(String(50), nullable=False)
    price_bucket = Column(String(100), nullable=False)
    grammage_bucket = Column(String(100), nullable=False)
    pack_type_bucket = Column(String(50), nullable=False)
    total_market_sales = Column(Float, default=0.0)
    amazon_sales = Column(Float, default=0.0)
    qcomm_sales = Column(Float, default=0.0)
    gcpl_sales = Column(Float, default=0.0)
    gcpl_presence_share = Column(Float, default=0.0)
    is_whitespace = Column(Boolean, default=False)
    rank_by_size = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

# --- PHASE 6 MODELS ---

class PlatformMultiplierConfig(Base):
    __tablename__ = "platform_multiplier_configs"

    id = Column(Integer, primary_key=True, index=True)
    category_type = Column(String(50), nullable=False) # "home_care", "fabric_care", "insecticides", "mass_personal_care", "bpc", "baby_care"
    platform_name = Column(String(50), nullable=False)  # "flipkart", "nykaa", "myntra", "firstcry", "qcomm_total", "blinkit", "instamart", "zepto", "bigbasket"
    multiplier_value = Column(Float, default=1.0)
    source = Column(String(255), nullable=True)
    last_validated_at = Column(DateTime, default=datetime.datetime.utcnow)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class SeasonalityIndexConfig(Base):
    __tablename__ = "seasonality_index_configs"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True) # Null for global default
    month_number = Column(Integer, nullable=False) # 1-12
    index_value = Column(Float, default=100.0) # Default 100.0 = no seasonality adjustment
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class CharterAssessment(Base):
    __tablename__ = "charter_assessments"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    version = Column(Integer, default=1)
    
    # Inputs JSON (storing all user/config inputs for this run)
    inputs_json = Column(Text, nullable=False)
    
    # Dual-basis TAM outputs JSON
    tam_outputs_json = Column(Text, nullable=False)
    
    # 13 Stages Results JSON
    stages_results_json = Column(Text, nullable=False)
    
    # Final Verdict Summary
    final_verdict = Column(String(50), nullable=False) # "Go", "No-go", "Capability-gated", "Watch"
    hinged_assumptions_json = Column(Text, nullable=True)
    unresolved_stages_json = Column(Text, nullable=True)
    
    assessed_by = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

