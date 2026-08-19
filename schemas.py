from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

# --- USER & AUTH SCHEMAS ---

class UserBase(BaseModel):
    username: str

class UserCreate(UserBase):
    password: str
    role: str # "analyst" or "approver"

class UserResponse(UserBase):
    id: int
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    username: str

# --- TRACK SCHEMAS ---

class CategoryTrackBase(BaseModel):
    name: str
    code: str
    description: Optional[str] = None

class CategoryTrackResponse(CategoryTrackBase):
    id: int

    class Config:
        from_attributes = True

# --- CATEGORY SCHEMAS ---

class CategoryBase(BaseModel):
    name: str
    track_id: int
    keywords: Optional[str] = None
    geography: Optional[str] = None
    refresh_cadence: Optional[str] = None
    category_type: Optional[str] = "mass_personal_care"
    path_type: Optional[str] = "path_b"
    notes: Optional[str] = None
    trend_keywords: Optional[str] = None


class CategoryCreate(CategoryBase):
    pass

class CategoryResponse(CategoryBase):
    id: int
    created_at: datetime
    updated_at: datetime
    track: Optional[CategoryTrackResponse] = None

    class Config:
        from_attributes = True

# --- SETTINGS SCHEMAS ---

class SystemSettingBase(BaseModel):
    key: str
    value: str
    description: Optional[str] = None

class SystemSettingUpdate(BaseModel):
    value: str

class SystemSettingResponse(SystemSettingBase):
    class Config:
        from_attributes = True

# --- DATA CLEANING SCHEMAS ---

class AmazonCleanedSkuDataResponse(BaseModel):
    id: int
    upload_id: int
    category_id: int
    asin: str
    title: str
    brand: Optional[str] = None
    price: float
    units_sold: int
    revenue: float
    total_grammage_standard_unit: Optional[float] = None
    standard_unit: Optional[str] = None
    pack_count: int = 1
    grammage_parse_status: str = "unparsed"

    class Config:
        from_attributes = True

class Helium10UploadResponse(BaseModel):
    id: int
    category_id: int
    filename: str
    raw_count: int
    filtered_count: int
    duplicate_count: int
    cleaned_count: int
    total_revenue: float
    unparsed_grammage_count: int = 0
    created_at: datetime

    class Config:
        from_attributes = True

class Helium10DataResponse(BaseModel):
    upload: Optional[Helium10UploadResponse] = None
    skus: List[AmazonCleanedSkuDataResponse] = []

# --- TAM SCHEMAS ---

class TamCalculationUpdate(BaseModel):
    blinkit_tam: Optional[float] = None
    flipkart_multiplier: Optional[float] = None
    qcomm_multiplier: Optional[float] = None
    is_override: Optional[bool] = None
    override_tam: Optional[float] = None
    gcpl_ecomm_revenue: Optional[float] = None
    analyst_continuation: Optional[str] = None

class TamCalculationResponse(BaseModel):
    id: int
    category_id: int
    amazon_tam: float
    flipkart_multiplier: float
    flipkart_tam: float
    marketplace_tam: float
    blinkit_tam: float
    qcomm_multiplier: float
    qcomm_tam: float
    total_ecomm_tam: float
    
    # Phase 3 Fields
    is_override: bool
    override_tam: float
    active_cagr: float
    projected_y0_tam: float
    projected_y1_tam: float
    projected_y2_tam: float
    projected_y3_tam: float
    
    gcpl_ecomm_revenue: float
    projected_gcpl_y0: float
    projected_gcpl_y1: float
    projected_gcpl_y2: float
    projected_gcpl_y3: float
    
    analyst_continuation: Optional[str] = None
    
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# --- GROWTH SOURCE SCHEMAS ---

class GrowthSourceResponse(BaseModel):
    id: int
    category_id: int
    source_name: str
    url: Optional[str] = None
    snippet: Optional[str] = None
    cagr_value: float
    source_type: str
    is_confirmed: bool
    confirmed_by: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ManualGrowthSourceCreate(BaseModel):
    cagr_value: float
    source_name: str
    url: Optional[str] = None
    snippet: Optional[str] = None

# --- SIGNAL SCHEMAS ---

class GoogleTrendsDataResponse(BaseModel):
    id: int
    category_id: int
    keyword: str
    date: str
    search_index: float

    class Config:
        from_attributes = True

class RedditThemeResponse(BaseModel):
    id: int
    category_id: int
    post_id: int
    theme_type: str
    theme_name: str
    sentiment_score: float

    class Config:
        from_attributes = True

class RedditPostResponse(BaseModel):
    id: int
    category_id: int
    post_id: str
    title: str
    body: Optional[str] = None
    url: Optional[str] = None
    score: int
    comment_count: int
    posted_at: datetime
    sentiment_score: float
    sentiment_label: str
    themes: List[RedditThemeResponse] = []

    class Config:
        from_attributes = True

class SignalResponse(BaseModel):
    trends_average: float
    trends_wow_growth: float
    trends_mom_growth: float
    trends: List[GoogleTrendsDataResponse]
    posts: List[RedditPostResponse]
    trends_error: Optional[str] = None

# --- GOBBLECUBE SCHEMAS ---

class QCommCleanedSkuDataResponse(BaseModel):
    id: int
    upload_id: int
    category_id: int
    title: str
    brand: Optional[str] = None
    platform: str
    price: float
    offtake: float
    grammage: float
    total_grammage_standard_unit: Optional[float] = None
    standard_unit: Optional[str] = None
    pack_count: int = 1
    grammage_parse_status: str = "unparsed"
    pack_metadata: Optional[str] = None

    class Config:
        from_attributes = True

class GobbleCubeUploadResponse(BaseModel):
    id: int
    category_id: int
    filename: str
    platform: str
    raw_count: int
    cleaned_count: int
    total_offtake: float
    unparsed_grammage_count: int = 0
    created_at: datetime

    class Config:
        from_attributes = True

class UnparsedSkuItemResponse(BaseModel):
    id: int
    source: str  # "amazon" or "qcomm"
    title: str
    brand: Optional[str] = None
    price: float
    sales: float  # revenue or offtake
    total_grammage_standard_unit: Optional[float] = None
    standard_unit: Optional[str] = None
    pack_count: int = 1
    grammage_parse_status: str = "unparsed"

class GrammageOverrideRequest(BaseModel):
    total_grammage_standard_unit: float
    standard_unit: str = "ml"  # "ml" or "g"
    pack_count: int = 1


class GobbleCubeDataResponse(BaseModel):
    upload: Optional[GobbleCubeUploadResponse] = None
    skus: List[QCommCleanedSkuDataResponse] = []

# --- TAXONOMY SCHEMAS ---

class AttributeTaxonomyCreate(BaseModel):
    category_id: Optional[int] = None
    attribute_type: str
    keyword: str
    canonical_value: str

class AttributeTaxonomyResponse(BaseModel):
    id: int
    category_id: Optional[int] = None
    attribute_type: str
    keyword: str
    canonical_value: str
    created_at: datetime

    class Config:
        from_attributes = True

# --- WHITESPACE SCHEMAS ---

class BucketDefinitionResponse(BaseModel):
    id: int
    category_id: int
    dimension: str
    strategy: str
    bucket_name: str
    min_val: float
    max_val: float

    class Config:
        from_attributes = True

class WhitespaceFindingResponse(BaseModel):
    id: int
    category_id: int
    format: str
    ingredient: str
    fragrance: str
    price_bucket: str
    grammage_bucket: str
    pack_type_bucket: str
    total_market_sales: float
    amazon_sales: float
    qcomm_sales: float
    gcpl_sales: float
    gcpl_presence_share: float
    is_whitespace: bool
    rank_by_size: int

    class Config:
        from_attributes = True

class WhitespaceComputeRequest(BaseModel):
    strategy: str = "quantile"
    min_sales_threshold: float = 50.0
    gcpl_max_presence: float = 0.05
    gcpl_brands: str = "GCPL,Godrej,Cinthol,Protekt,Magic"
    num_buckets: int = 5

class WhitespaceResultsResponse(BaseModel):
    total_clusters: int
    whitespace_count: int
    total_whitespace_revenue: float
    buckets: List[BucketDefinitionResponse]
    findings: List[WhitespaceFindingResponse]

# --- PHASE 6 SCHEMAS ---

class PlatformMultiplierConfigResponse(BaseModel):
    id: int
    category_type: str
    platform_name: str
    multiplier_value: float
    source: Optional[str] = None
    last_validated_at: datetime
    is_stale: bool = False

    class Config:
        from_attributes = True

class PlatformMultiplierUpdate(BaseModel):
    multiplier_value: float
    source: Optional[str] = None

class SeasonalityIndexConfigResponse(BaseModel):
    id: int
    category_id: Optional[int] = None
    month_number: int
    index_value: float

    class Config:
        from_attributes = True

class SeasonalityIndexUpdate(BaseModel):
    month_number: int
    index_value: float

class CharterAssessmentRunRequest(BaseModel):
    # Overrides / optional inputs
    page1_grossup_factor: float = 0.80 # 0.80 or 0.75
    is_genuine_page1: bool = True
    pull_month: int = 8 # Month number 1-12
    
    # Platform sales & shares for Share Inversion (Rank 1)
    anchor_brand_name: str = "GCPL"
    anchor_amazon_sales: Optional[float] = None
    anchor_amazon_share: Optional[float] = None
    anchor_flipkart_sales: Optional[float] = None
    anchor_flipkart_share: Optional[float] = None
    anchor_nykaa_sales: Optional[float] = None
    anchor_nykaa_share: Optional[float] = None
    anchor_myntra_sales: Optional[float] = None
    anchor_myntra_share: Optional[float] = None
    anchor_firstcry_sales: Optional[float] = None
    anchor_firstcry_share: Optional[float] = None
    anchor_blinkit_sales: Optional[float] = None
    anchor_blinkit_share: Optional[float] = None
    anchor_instamart_sales: Optional[float] = None
    anchor_instamart_share: Optional[float] = None
    anchor_zepto_sales: Optional[float] = None
    anchor_zepto_share: Optional[float] = None
    anchor_bigbasket_sales: Optional[float] = None
    anchor_bigbasket_share: Optional[float] = None
    anchor_amazon_now_sales: Optional[float] = None
    anchor_amazon_now_share: Optional[float] = None
    anchor_fk_minutes_sales: Optional[float] = None
    anchor_fk_minutes_share: Optional[float] = None
    
    # Qcomm Blinkit File check override
    qcomm_file_is_mrp: bool = True
    qcomm_file_is_brand_level: bool = False
    
    # Part B Hurdle Inputs
    channel_growth_rate: float = 0.19 # 19% default
    nsv_realisation: float = 0.60 # 60%
    darkstore_plan_on_file: bool = False
    cannibalisation_type: str = "new_category" # "new_category", "complement", "adjacent_use", "partial_substitute", "line_extension"
    
    cogs_pct_nsv: Optional[float] = 45.0 # COGS % of NSV
    ad_pct_nsv: Optional[float] = 20.0 # Ad spend % of NSV
    discount_pct_gsv: Optional[float] = 15.0 # Discount % of GSV
    
    ad_environment: str = "moderate" # "low_cpc", "moderate", "high_cpc", "very_high_cpc"
    mfg_gap_exists: bool = False
    year2_ad_decay_mechanism: bool = True # True if pull mechanism exists
    defensible_whitespace_gap: bool = True # True if defensible gap exists from Phase 5
    
    # Analyst manual entries if Go
    recommended_price_point: Optional[str] = None
    usp: Optional[str] = None
    pack_format: Optional[str] = None
    brand_architecture: Optional[str] = None

class CharterAssessmentResponse(BaseModel):
    assessment_id: int
    category_id: int
    category_name: str
    category_type: str
    path_type: str
    version: int
    final_verdict: str
    hinged_assumptions: List[str]
    unresolved_stages: List[str]
    tam_outputs: dict
    threshold_tam_cr: float
    threshold_nsv_today_cr: float
    threshold_nsv_decision_cr: float
    stages: List[dict]
    assessed_by: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


