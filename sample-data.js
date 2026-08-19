/* ==========================================================================
   Category Whitespace Automation Platform - Pre-loaded Sample Datasets
   ========================================================================== */

window.WHITESPACE_SAMPLE_DATA = {
    // Track A Preset: Hair Care - Anti-Dandruff Scalp Serums
    trackA: {
        categoryName: "Anti-Dandruff Scalp Serums",
        track: "Track A",
        cadence: "Monthly",
        keywords: "anti-dandruff serum, scalp drops, tea tree serum, salicylic scalp serum, scalp treatment",
        geography: "India (E-Commerce + Quick-Comm)",
        notes: "Evaluating specialized sub-segment opportunity within GCPL Hair Care portfolio.",
        gcplEcom: 45.0,
        gcplTotalChannel: 450.0,
        blinkitTam: 18.0
    },

    // Track B Preset: Air Fresheners - Smart Car Air Diffusers
    trackB: {
        categoryName: "Smart Car Air Diffusers",
        track: "Track B",
        cadence: "Monthly",
        keywords: "car diffuser, smart fragrance diffuser, car aromatheraphy, automatic car freshener",
        geography: "India (E-Commerce + Quick-Comm)",
        notes: "Evaluating parent-level new category entry for GCPL Home Care / Air Care portfolio.",
        gcplEcom: 0.0,
        gcplTotalChannel: 600.0,
        blinkitTam: 12.0
    },

    // Raw Helium-10 Amazon Data (includes dirty rows: duplicates, zero revenue, < 10k revenue)
    rawHelium10: [
        // Valid top SKUs
        { serial: "1", asin: "B09X1K89AA", title: "Minimalist 18% Hair Growth & Anti-Dandruff Serum 50ml", brand: "Minimalist", price: 799, units: 14500, revenue: 11585500 },
        { serial: "2", asin: "B08N5QZ7BB", title: "Bare Anatomy Anti-Dandruff Scalp Serum 45ml", brand: "Bare Anatomy", price: 650, units: 12800, revenue: 8320000 },
        { serial: "3", asin: "B07P2V99CC", title: "Pilgrim Salicylic Acid Scalp Drops 50ml", brand: "Pilgrim", price: 595, units: 11000, revenue: 6545000 },
        { serial: "4", asin: "B0B8K3M4DD", title: "Biolage Advanced Scalp Sync Serum 100ml", brand: "Biolage", price: 950, units: 6200, revenue: 5890000 },
        
        // Exact Duplicate Revenue & Duplicate ASIN to be sanitized (user's explicit requirement!)
        { serial: "5", asin: "B09X1K89AA", title: "Minimalist 18% Hair Growth & Anti-Dandruff Serum 50ml (Duplicate Row)", brand: "Minimalist", price: 799, units: 14500, revenue: 11585500 },
        { serial: "6", asin: "B08N5QZ7BB", title: "Bare Anatomy Anti-Dandruff Scalp Serum 45ml (Duplicate Entry)", brand: "Bare Anatomy", price: 650, units: 12800, revenue: 8320000 },
        { serial: "7", asin: "B09DUPLICATE", title: "Duplicate Revenue Test Product 50ml", brand: "TestBrand", price: 595, units: 11000, revenue: 6545000 }, // Exact duplicate revenue 6,545,000

        // Additional valid SKUs
        { serial: "8", asin: "B09C3N77EE", title: "The Derma Co 2% Salicylic Acid Scalp Serum 50ml", brand: "The Derma Co", price: 499, units: 9800, revenue: 4890200 },
        { serial: "9", asin: "B08L2K66FF", title: "L'Oreal Professionnel Scalp Advanced Serum 90ml", brand: "L'Oreal", price: 1400, units: 3100, revenue: 4340000 },
        { serial: "10", asin: "B09M5T88GG", title: "Dot & Key Scalp Care Clarifying Serum 50ml", brand: "Dot & Key", price: 595, units: 6500, revenue: 3867500 },
        { serial: "11", asin: "B0A1M2N3HO", title: "Soulflower Tea Tree Scalp Oil Serum 30ml", brand: "Soulflower", price: 399, units: 8200, revenue: 3271800 },
        { serial: "12", asin: "B0B4P5Q6RS", title: "Plum Tea Tree Scalp Rescue Drops 50ml", brand: "Plum", price: 525, units: 5800, revenue: 3045000 },
        { serial: "13", asin: "B0C7T8U9VW", title: "Mamaearth Tea Tree Scalp Serum 100ml", brand: "Mamaearth", price: 499, units: 5100, revenue: 2544900 },
        
        // Dirty Rows to be filtered (0 or < 10,000 revenue)
        { serial: "14", asin: "B0ZERO0000", title: "Discontinued Scalp Serum Sample", brand: "Generic", price: 299, units: 0, revenue: 0 },
        { serial: "15", asin: "B0LOW10000", title: "Obsolete Anti-Flake Liquid 10ml", brand: "OffBrand", price: 199, units: 20, revenue: 3980 },
        { serial: "16", asin: "B0MALFORM", title: "N/A Malformed Listing", brand: "N/A", price: 0, units: 0, revenue: 0 }
    ],

    // GobbleCube Quick-Commerce Sample Dataset (Blinkit / Instamart / Zepto)
    gobbleCubeData: [
        { title: "Bare Anatomy Anti-Dandruff Scalp Serum 45ml", brand: "Bare Anatomy", price: 650, grammage: "45ml", format: "Water-based Serum", ingredient: "Salicylic Acid", fragrance: "Unscented", pack: "Single", platform: "Blinkit", offtakeCr: 8.5 },
        { title: "Minimalist Salicylic & Tea Tree Scalp Drops 50ml", brand: "Minimalist", price: 799, grammage: "50ml", format: "Serum Drops", ingredient: "Tea Tree", fragrance: "Herbaceous", pack: "Single", platform: "Zepto", offtakeCr: 9.2 },
        { title: "Pilgrim Scalp Clear Fluid 50ml", brand: "Pilgrim", price: 595, grammage: "50ml", format: "Liquid Fluid", ingredient: "Salicylic Acid", fragrance: "Mild Citrus", pack: "Single", platform: "Instamart", offtakeCr: 6.1 },
        { title: "The Derma Co 2% Salicylic Scalp Spray 100ml", brand: "The Derma Co", price: 499, grammage: "100ml", format: "Spray Mist", ingredient: "Salicylic Acid", fragrance: "Unscented", pack: "Single", platform: "Blinkit", offtakeCr: 5.4 },
        { title: "Dot & Key Scalp Relief Drop 50ml", brand: "Dot & Key", price: 595, grammage: "50ml", format: "Serum Drops", ingredient: "Tea Tree", fragrance: "Fresh Floral", pack: "Single", platform: "Instamart", offtakeCr: 4.8 },
        { title: "Plum Anti-Dandruff Mist Spray 100ml", brand: "Plum", price: 525, grammage: "100ml", format: "Spray Mist", ingredient: "Tea Tree", fragrance: "Citrus", pack: "Single", platform: "Zepto", offtakeCr: 3.9 }
    ],

    // 12-Month Google Trends Search Interest Time Series
    googleTrendsData: {
        labels: ["Aug 25", "Sep 25", "Oct 25", "Nov 25", "Dec 25", "Jan 26", "Feb 26", "Mar 26", "Apr 26", "May 26", "Jun 26", "Jul 26"],
        values: [48, 52, 58, 64, 70, 68, 74, 82, 85, 88, 91, 95],
        average: 72.9
    },

    // Identified Whitespace Matrix Clusters (Format vs Price vs Grammage)
    whitespaceClusters: [
        {
            rank: 1,
            cluster: "Non-Sticky Water-based Scalp Mist (Spray)",
            priceRange: "₹350 - ₹500",
            grammage: "100ml",
            marketSalesCr: 24.5,
            gcplPresence: "Zero GCPL Presence",
            viability: "HIGH OPPORTUNITY",
            viabilityClass: "badge-success"
        },
        {
            rank: 2,
            cluster: "2% Salicylic Acid Direct Scalp Drops",
            priceRange: "₹500 - ₹700",
            grammage: "50ml",
            marketSalesCr: 38.2,
            gcplPresence: "Low GCPL Presence",
            viability: "HIGH OPPORTUNITY",
            viabilityClass: "badge-success"
        },
        {
            rank: 3,
            cluster: "Tea Tree & Biotin Dual Active Serum",
            priceRange: "₹300 - ₹450",
            grammage: "60ml",
            marketSalesCr: 16.8,
            gcplPresence: "Zero GCPL Presence",
            viability: "MEDIUM OPPORTUNITY",
            viabilityClass: "badge-warning"
        },
        {
            rank: 4,
            cluster: "Heavy Oil-based Scalp Drops",
            priceRange: "₹200 - ₹350",
            grammage: "100ml",
            marketSalesCr: 8.4,
            gcplPresence: "High Competitor Saturation",
            viability: "LOW / SATURATED",
            viabilityClass: "badge-danger"
        }
    ]
};
