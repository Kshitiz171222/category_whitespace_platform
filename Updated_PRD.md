Category Whitespace Automation Platform
Executive Summary
This document defines the end-to-end technical design and product requirements for a category whitespace automation platform intended to support GCPL's two-track category identification methodology: Track A for existing categories where GCPL already has a play, and Track B for new categories where GCPL can enter. The platform is designed to automate the repeatable backend work across TAM computation, growth sourcing, Google Trends analysis, Reddit perception analysis, SKU-level whitespace identification, scorecard generation, and alerting, while keeping Helium-10 and GobbleCube as manual upload steps because these data sources are not reliably available as self-serve public APIs.
The core design principle is that the system should reduce analyst effort without hiding business judgment. As a result, mandatory calculations such as the 1% e-commerce channel-business rule are automated and shown clearly, but continuation decisions remain analyst-controlled rather than auto-approved or auto-rejected.
Following the mid-review with the E-commerce Head, this version also adds a strategic decision layer on top of the original data-and-scoring engine — covering long-range category sizing to 2030, mix and pack-size feasibility, right-to-win assessment, and a three-horizon whitespace view. These additions are detailed in Section 21.
Context and Business Need
The current workflow depends on multiple manual tools and fragmented steps: Google Trends exports, Helium-10 Chrome-extension exports, manual cleaning of Amazon data, report reading for CAGR and growth trends, Reddit reading for qualitative sentiment, pivot-table creation for market-share analysis, and manual scorecard preparation in Excel. This approach creates delays, inconsistent analyst output, weak traceability of assumptions, and poor repeatability when the same category must be monitored weekly or monthly.
The platform is intended to standardize this process into a governed workflow. It should store every input, distinguish sourced values from analyst-entered values, automatically recompute downstream metrics when fresh files are uploaded, and produce a unified output that can be reviewed in a web application and distributed as an Excel scorecard.
Product Vision
The platform should act as a category-decision operating system for whitespace evaluation. It should combine manually uploaded commerce data, automatically fetched public-signal data, and analyst-approved market-growth figures into a single workflow that can answer these questions consistently:
Is the category sizeable enough to evaluate further?
Is the category or sub-segment growing fast enough to matter?
Is there a meaningful whitespace at SKU, format, ingredient, fragrance, price, or grammage level?
Does the category clear the mandatory 1% e-commerce channel-business bar?
What evidence supports or challenges the opportunity from search and Reddit perception signals?
(New) Does GCPL actually have the right to win in this category, and can a ₹100 Cr outcome realistically be built from it?
This product vision aligns with standard PRD guidance that software requirements should clearly separate goals, functional requirements, non-functional requirements, dependencies, risks, and release scope.
Scope
In Scope
Track A and Track B category setup.
Manual upload and automated parsing of Helium-10 raw exports.
Manual upload and automated parsing of GobbleCube files.
Automated TAM computation using cleaned marketplace data plus business rules.
Automated search for CAGR and category growth with analyst confirmation and fallback to manual entry.
Google Trends analysis using automated backend retrieval.
Reddit perception analysis using API-driven retrieval and NLP summarization.
SKU-level whitespace identification using title extraction and bucketing logic.
Excel scorecard generation with charts.
Email delivery of scorecards and alerts.
Scheduled refresh for recurring analyses.
(New) 2030 category mix and channel-outlook projection.
(New) ₹100 Cr feasibility check (current mix, variant need, pack-size profitability).
(New) Market-share growth attribution (new-SKU-driven vs. organic).
(New) Category-of-the-future indicator scoring.
(New) Right-to-win assessment and category landscape view.
(New) Three-horizon whitespace view (Here-and-Now / Mid-Term / Long-Term) with 2-year trend.
Out of Scope
Full automation of Helium-10 data retrieval from the browser extension.
Direct scraping of licensed, paywalled reports without analyst approval or access rights.
Fully automated strategic interpretation of Reddit data into launch decisions.
Full automation of the "Right to Win" dimension — this remains a manual or semi-manual business input, informed but not decided by the system (see Section 21.5).
Users and Stakeholders
User Type	Responsibilities	Primary Needs
Category Analyst	Creates categories, uploads files, confirms growth figures, reviews whitespace outputs	Fast workflow, audit trail, reusable templates
Category Manager	Reviews analyses, enters qualitative business inputs, approves continuation	Reliable summary, decision support, Excel output
Leadership / Strategy	Consumes output, tracks viable categories	Clear gating logic, transparent assumptions
Engineering / Data Team	Builds and maintains system	Stable schema, modular pipeline, manageable integrations
Core Methodology Model
The platform supports two tracks.
Track A covers existing categories where GCPL already participates, and analysis is done at the sub-segment level. The TAM and growth logic remains the same as the broader workflow, but category definition and downstream whitespace analysis use sub-segment keywords, sub-segment SKU sets, and sub-segment TAM boundaries.
Track B covers new categories where GCPL does not currently play, and analysis is done at the parent-category level. The same workflow applies, but initial keywording, TAM framing, and report searching use parent-category scope rather than sub-segment scope.
End-to-End Workflow Design
1. Category Setup and Track Tagging
An analyst creates a category record in the system and assigns Track A or Track B. This can be done through a manual dropdown or by ingesting a team-provided document that indicates the classification. The track value changes scope configuration only; it does not create a separate code path for the pipeline. Required inputs at setup: category name, Track A/B, seed keywords, geography (if needed), refresh cadence preference (weekly or monthly), and optional analyst notes.
2. Helium-10 Upload and Cleaning Pipeline
Helium-10 remains a manual upload step. The analyst exports the raw sheets and uploads them into the platform. The backend then runs the mandatory cleaning logic:
Merge all uploaded Helium-10 sheets into one normalized table.
Remove the first serial-number column.
Remove rows where revenue is 0 or less than 10,000.
Identify duplicate values and remove duplicate ASIN and revenue combinations.
(New) Separately, remove duplicate values within the revenue column on its own — no two rows in the cleaned dataset should share the same revenue figure, even if their ASINs are different. This is a stricter, independent check from the ASIN+revenue combination rule above: that rule only removes a row when both the ASIN and the revenue match another row, while this rule removes a row purely because its revenue number repeats elsewhere in the column, regardless of ASIN. When a revenue value repeats across multiple rows, keep only the first occurrence (after the data has already been sorted using the existing rules above) and drop the rest. This step must run after the ASIN+revenue duplicate check, so both layers of de-duplication apply to the final cleaned dataset.
Sort revenue from high to low.
Remove irrelevant or malformed rows, including rows with N/A markers.
Preserve and normalize required columns such as ASIN, title, brand, revenue, units sold, price, size, and other usable metadata.
This cleaned dataset becomes the canonical marketplace dataset for downstream TAM computation, market-share pivots, rank-3 reference sizing, and SKU-level whitespace analysis.
3. TAM Computation Engine
Step 1 — Amazon TAM: computed (not manually typed) from cleaned Helium-10 revenue sum — 30-day category revenue × 12.
Step 2 — Flipkart TAM: estimated as 50% of Amazon TAM. This multiplier must be configurable in an admin settings table, since it may change.
Step 3 — Marketplace TAM: Amazon TAM + Flipkart TAM.
Step 4 — Blinkit TAM and Q-comm TAM: Blinkit TAM is a manual analyst input (no reliable public API exists). Total Q-comm TAM = Blinkit TAM × 2.
Step 5 — Total E-comm TAM: Marketplace TAM + Total Q-comm TAM.
The platform should store all intermediate values separately rather than only the final total, so analysts can audit assumptions or update one part without recalculating everything manually.
4. CAGR and Growth Sourcing
Two-Year CAGR: the platform first attempts to fetch a category CAGR from credible reports/articles via automated search. A found figure is shown to the analyst for confirmation before being committed. If nothing reliable is found, a manual-entry fallback field is stored with a `user_provided` marker and optional source note.
3–5 Year Growth Trend: same search-first approach — the system searches for growth trends, collecting source URLs, snippets, and extracted percentages for analyst review. If no usable source exists, the analyst can upload the source document or manually enter the value with a note.
After the total market size is calculated, the system asks the user whether to proceed with the calculated e-commerce TAM or override it manually. If "Yes," the flow proceeds with the calculated figure. If "No," a box is shown to type the number manually, and that manually entered figure becomes the new correct TAM for all downstream analysis.
Revised TAM Projection: once a growth figure is confirmed, the platform computes revised category size for the current year and the next three years, based on the selected CAGR/growth assumption.
5. GCPL Internal Business Inputs
The system asks for current GCPL e-commerce business and current total channel business. These are internal values and therefore manual by design. The platform should version these inputs because they influence threshold checks and business sizing outputs.
6. Mandatory 1% Gate and Rank-3 Reference
Mandatory 1% Rule (the gate): any new business should do at least 1% of total channel business on e-commerce, with the channel assumed to grow at 18–20% over the next three years in planning terms. The platform computes projected channel business in year 3, then computes the required minimum business equal to 1% of that value. This must be clearly labeled as mandatory and independent of the rank-3 reference.
Rank-3 Reference (informational, not a gate): derived from the market share of the SKU in third position, based on Helium-10 pivot-table outputs. The system builds a brand-to-ASIN market-share view, identifies the SKU/brand in third position, reads its market-share percentage, and multiplies that percentage by projected year-3 TAM to estimate the revenue needed to reach rank 3 in three years. Shown beside the 1% rule output as a strategic reference; it must not block the flow.
Analyst Continuation Prompt: regardless of computed values, the system asks the analyst whether to continue or stop, after showing current TAM values, growth/CAGR values, the mandatory 1% gate output, and the rank-3 reference estimate. The system should not auto-stop or auto-proceed, but should visually highlight whether the mandatory 1% rule appears to be passed or not.
7. Keyword Volumes, Google Trends, and Reddit
Keyword Volumes: treated as part of the Helium-10 upload rather than a separate paid API integration, since external Amazon keyword APIs (Jungle Scout, DataForSEO) are not meaningfully free.
Google Trends: automated backend-side using unofficial libraries such as pytrends today, with the official Trends API considered later if access is approved. The pipeline takes seed/top extracted keywords, retrieves 12-month history, computes a combined search index by summing keyword indices row-wise, computes week-on-week/month-on-month growth, computes the single averaged search-index figure used for scorecarding, and stores chart-ready time-series output.
Reddit Perception and Trend Analysis: a hybrid workflow — automation collects and organizes data, but does not make the final strategic call.
What automation can do: search posts/comments mentioning the category or whitespace attributes via Reddit's API or an approved search API; extract titles, bodies, comment counts, scores, timestamps; run sentiment classification and topic clustering; detect mentions of specific fragrances, formats, ingredients, or complaints; produce trend charts of theme frequency/sentiment over time; surface representative quotes for analyst review.
What remains human judgment: deciding whether a discussion cluster represents a genuine whitespace opportunity or noisy chatter; weighting Reddit opinion against market-size data; translating perception into launch strategy. This is presented as an evidence panel, not an automated decision engine.
8. GobbleCube Upload Integration
GobbleCube is treated as a manual upload data source similar to Helium-10, since it functions as an analytics platform for brands rather than exposing a public developer API. The platform supports an upload template/parser mapping so GobbleCube exports normalize into the internal SKU schema. Key quick-commerce fields: product title, grammage, competitor offtake, platform, brand, price (if available), and any included pack metadata.
9. SKU-Level Whitespace Identification
The central analytical output once a category is deemed sizeable enough to continue.
Attribute Extraction from Product Titles: format, ingredient, fragrance, pack-size type (single/double/multipack), and other category-specific markers via dictionaries or analyst-added taxonomies. Rule-based extractor first, with optional ML enhancement later.
Bucket Generation: 4–5 major buckets for price, grammage, and pack size. Bucketing strategy must be configurable — equal-width for some categories, quantile-based for skewed distributions.
Market Presence and Sales Estimation: Amazon buckets estimated using the revenue column; quick-commerce buckets estimated using the competitor offtakes column, with grammage read directly from source data if present.
Whitespace Flagging Logic: a whitespace candidate exists when market sales in a bucket/attribute cluster are meaningful and GCPL presence is absent or meaningfully low in that same cluster. Output ranked by market size, optionally filterable by format, ingredient, fragrance, price, grammage, or pack type.
(New — see Section 21.7) Every flagged whitespace candidate must also be classified into one of three time horizons — Here-and-Now, Mid-Term, or Long-Term — and shown against its 2-year historical trend.
10. Scoring Framework
The scorecard preserves the logic of the initial document's five dimensions while reflecting practical data availability. Suggested dimensions: Need Intensity, TAM/Market Size, Category Growth, Competitive Whitespace, Economic Attractiveness, and Right to Win (manual/semi-manual — see Section 21.5 for the added structure around this). Scores are computed from rule tables stored in the backend rather than hard-coded, so business teams can update thresholds without redeploying the application.
11. Output Artifacts
Web Dashboard: TAM breakdown; growth/CAGR sources and analyst confirmations; mandatory 1% gate status; rank-3 reference estimate; trends chart; Reddit evidence panel; whitespace heatmaps and bucket tables; final scorecard; (new) 2030 mix and channel outlook view; (new) right-to-win and category-landscape panel; (new) three-horizon whitespace view.
Excel Scorecard: a downloadable workbook with charts and structured tables. openpyxl is appropriate when the workbook must be opened, edited, and enhanced with embedded chart objects and styling; xlsxwriter is an alternative if reports are always generated from scratch, but openpyxl better suits editable, chart-linked workbooks.
12. Recommended Technical Architecture
Layer	Recommendation	Reasoning
Frontend	Next.js / React	Fits a modern internal web app, aligns with JS-heavy teams
Backend API	Python FastAPI or Node.js NestJS	Python is strong for parsing and Excel; Node is strong for product delivery
Data processing	Python services	pandas/openpyxl ecosystem is ideal for file cleaning and workbook creation
Database	PostgreSQL or MariaDB	Relational schema fits scorecards, jobs, uploads, and approvals
Object storage	S3-compatible bucket	Store raw uploads and generated files
Job queue / scheduler	BullMQ, Celery, or Airflow	Required for refresh jobs, report generation, retries
Search / NLP	Python NLP stack or hosted LLM pipeline	Supports sentiment, topic clustering, and title extraction
Email	Gmail API with OAuth2 or Nodemailer over Gmail API	Supports sending attachments and analyst notifications
Architecture Pattern: a modular monolith or service-oriented backend with clear domain modules — Category Service, Upload Service, Data Cleaning Service, TAM & Growth Service, Trends Service, Reddit Insights Service, Whitespace Engine, Scorecard Service, Reporting & Email Service, and (new) Strategic Layer Service (covering the 2030 mix projection, right-to-win, and horizon classification described in Section 21). This keeps v1 manageable while making it easy to split heavy compute modules into background workers later.
13. Data Model — Core Tables
`categories`, `category_tracks`, `helium10_uploads`, `gobblecube_uploads`, `amazon_cleaned_sku_data`, `qcomm_cleaned_sku_data`, `tam_calculations`, `growth_sources`, `gcpl_business_inputs`, `threshold_evaluations`, `keyword_volume_data`, `google_trends_data`, `reddit_posts`, `reddit_themes`, `sku_attribute_tags`, `bucket_definitions`, `whitespace_findings`, `scorecards`, `generated_reports`, `job_runs`, `audit_logs`, (new) `category_mix_projections`, (new) `right_to_win_assessments`, (new) `whitespace_horizon_tags`.
Important Schema Design Principles: preserve raw uploads separately from cleaned tables; store source provenance for every sourced number; mark analyst-entered values explicitly; version threshold rules and score conditions; store every generated scorecard as a snapshot.
14. Functional Requirements
Category Setup: create records with Track A/B tagging; support weekly/monthly cadence; maintain a full audit trail of setup changes.
Uploads and Parsing: support Helium-10 and GobbleCube upload/parsing; reject malformed files with clear validation errors; preserve upload versions.
TAM and Growth: compute Amazon TAM from cleaned Helium-10 data; compute Flipkart TAM as 50% of Amazon TAM; compute Q-comm TAM as Blinkit TAM × 2; compute Total E-comm TAM as Marketplace TAM + Q-comm TAM; search for CAGR/growth sources before exposing manual fallback.
Threshold Logic: compute the mandatory 1% e-commerce channel-business gate; compute rank-3 reference revenue from third-position market share; display both outputs clearly; always request analyst continuation input.
Search and Perception Signals: parse keyword-volume data from Helium-10 uploads; automate Google Trends retrieval and scoring; automate Reddit retrieval and perception summarization.
Whitespace Analysis: extract title-level attributes; bucket price, grammage, and pack size; aggregate revenue/offtake by bucket; identify whitespace candidates where GCPL presence is low and market sales are meaningful.
Reporting: generate a dashboard view; generate an Excel scorecard with charts; email scorecards and alerts to the configured recipient.
(New — Section 21) Compute a 2030 category mix and channel-wise outlook per category; run the ₹100 Cr feasibility check against current mix, variant options, and pack-size profitability; attribute competitor market-share growth to new-SKU launches vs. organic growth; score category-of-the-future indicators; capture the right-to-win assessment and category landscape view; classify every whitespace finding into Here-and-Now / Mid-Term / Long-Term with a 2-year trend line.
15. Non-Functional Requirements
Performance: process a standard category run, excluding manual wait time, within a few minutes under ordinary dataset sizes.
Reliability: background jobs should retry on transient failure and record full error context for investigation.
Security: role-based access separating analyst and approver permissions; uploaded files stored in secure object storage; Gmail access via OAuth2 and scoped permissions.
Auditability: every calculated output should be traceable to a file upload, a sourced article/report, or a user-entered value.
Maintainability: business rules such as multipliers, thresholds, scoring cutoffs, and bucket logic should be configurable in data tables rather than buried in code.
16. UX and Workflow Requirements
The interface should guide the analyst through a staged workflow rather than a flat data-entry form. Recommended stages: Setup → Upload Helium-10 → Review TAM → Confirm growth sources → Enter GCPL internal inputs → Review threshold outputs → Choose continue or stop → Upload GobbleCube → Review whitespace outputs and scorecard → (new) Review 2030 mix, right-to-win, and three-horizon whitespace view → Export and email. Every stage should show completion state, data freshness, and missing dependencies.
17. Implementation Plan
Phase 1 — Foundation: finalize schema; set up auth, storage, and background jobs; build category setup flow.
Phase 2 — Helium-10 and TAM Engine: upload pipeline; cleaning rules; TAM computation; threshold settings store.
Phase 3 — Growth Source Workflow: search workflow for CAGR/growth; analyst confirmation UI; manual fallback fields.
Phase 4 — Trends and Reddit: Google Trends ingestion; Reddit ingestion; sentiment and topic extraction.
Phase 5 — GobbleCube and Whitespace Engine: GobbleCube parser; attribute extraction; bucket generation; whitespace scoring.
Phase 6 — Strategic Layer (New): 2030 mix projection module; ₹100 Cr feasibility check; market-share growth attribution; category-of-the-future indicators; right-to-win and landscape view; three-horizon whitespace classification.
Phase 7 — Reporting and Alerts: Excel generator; dashboard views; email notifications; scheduled refreshes.
Phase 8 — QA and Rollout: end-to-end testing; historical backfill on a few categories; stakeholder UAT; production release.
18. Risks and Mitigations
Risk	Impact	Mitigation
Helium-10 export format changes	Parser breaks	Versioned parser and schema validation
Growth figures are unavailable publicly	Gaps in automation	Search-first + manual fallback
Reddit signals are noisy	Misleading insights	Present as qualitative evidence, not decision output
GobbleCube export schema varies	Mapping complexity	Configurable upload templates
Business rules change frequently	Logic drift	Externalize thresholds and multipliers
Google Trends API access is delayed	Limited official support	Use pytrends initially
(New) 2030 projections and right-to-win assessments rely on qualitative/external inputs	Subjective outputs presented as if precise	Clearly label projected/qualitative fields as assumptions, versioned and attributed to their source, never blended silently into hard TAM numbers
19. MVP Recommendation
A realistic MVP should include: category setup and track tagging; Helium-10 upload and cleaning; TAM engine; CAGR/growth confirmation workflow; mandatory 1% rule and rank-3 reference computation; Google Trends automation; basic Reddit perception analysis; GobbleCube upload; SKU bucketing and whitespace output; Excel scorecard generation. This is enough to replace the most painful manual work while preserving the analyst in the loop. The Section 21 strategic layer is recommended as a fast-follow (Phase 6) rather than part of the initial MVP, since it depends on richer external/qualitative inputs than the core data pipeline.
20. Final Recommendation
The strongest implementation approach is a backend-first workflow platform where Helium-10 and GobbleCube remain manual upload gates, while all downstream computation, cleaning, trend analysis, Reddit summarization, threshold evaluation, and reporting are automated. This approach is materially more feasible than browser automation, better aligned with backend computation requirements, and easier to govern over time. A successful rollout depends less on advanced AI and more on disciplined workflow design: strict provenance tracking, configurable business rules, robust file parsing, and clear human review checkpoints. If those are built well, the platform can become the system of record for category whitespace evaluation — now extended, per the E-commerce Head's review, into a genuine strategic decision layer rather than just another reporting tool.
---
21. Strategic Decision Layer — E-Commerce Head's Mid-Review Additions
The mid-review raised a set of strategic questions that the original data pipeline (TAM, growth, whitespace buckets, scorecard) does not fully answer on its own. These questions are less about "what is the market size" and more about "should GCPL actually go after this, and how." This section translates each review point into a clear product requirement so the developer can build it without needing the original review notes.
21.1 Category Scope Looking Out to 2030
What was asked: How will the category mix look by 2030? What will the channel-wise outlook be, and how will segments look specifically within e-commerce?
What this means for the product: For every category (and its sub-segments, in Track A), the platform should let the analyst build a forward-looking view of how the category's mix is expected to evolve — by sub-segment, by format, and by channel (offline vs. total e-commerce vs. quick-commerce) — up to the year 2030. This is not something the system can calculate purely from Helium-10/GobbleCube data, since that data only reflects today's market. Instead, the platform should:
Provide a structured input screen where the analyst can lay out the expected category mix for 2025, a mid-point year, and 2030 — broken down by sub-segment and by channel.
Allow these figures to be sourced from external market reports (with the source and date recorded) or entered as analyst judgment (clearly marked as such).
Show a simple visual (stacked bar or line chart) of how the mix and channel split are expected to shift over time, so a reviewer can see at a glance whether e-commerce's share of the category is growing, shrinking, or staying flat.
Store this as a first-class "2030 Category Mix Projection" record linked to the category, separate from the TAM/growth numbers, so it's clear this is a forward-looking planning view and not a computed historical fact.
21.2 How to Win in That Future Mix
What was asked: Given how the mix will look, how does GCPL win in it?
What this means for the product: Once the 2030 mix projection exists, the platform should give the analyst a simple, guided space to write down the "how we win" narrative against that projection — for example, which sub-segments or formats GCPL should prioritize as the mix shifts, and why. This should sit directly alongside the 2030 mix chart (from 21.1) so the numbers and the narrative are always reviewed together, not filed in separate documents. This is a structured text/notes field, not something the system computes on its own — the platform's job here is to make sure the narrative is captured, versioned, and never gets lost or disconnected from the numbers that prompted it.
21.3 The ₹100 Crore Feasibility Check
What was asked: Can ₹100 Cr be achieved with the current product mix for any given sub-segment? If not, does GCPL need a new variant? Is the current pack size profitable, and if not, should GCPL move to a larger pack size? Is any of this actually enough to drive ₹100 Cr?
What this means for the product: This is a decision tree, and the platform should walk the analyst through it step by step rather than leaving it as an open question:
Step 1 — Test the current mix. Using the sub-segment's existing SKU mix and the TAM/growth figures already computed by the platform, show a simple projection of what revenue GCPL's current mix could realistically reach. Compare this against the ₹100 Cr target.
Step 2 — If the current mix falls short, flag the gap clearly and prompt the analyst with the question: "Would a new variant close this gap?" The analyst can attach or describe the proposed variant, and the platform stores this as a linked "variant opportunity" note against the sub-segment.
Step 3 — Check pack-size profitability. Using the price/grammage data already collected in the whitespace bucketing (Section 9), show whether the current pack size sits in a profitable price-per-gram band compared to competitor SKUs in the same bucket. If it doesn't look profitable, prompt the analyst with: "Would moving to a larger pack size help?" and let them note the proposed pack size.
Step 4 — Final sufficiency check. After variant and/or pack-size options are considered, show a simple summary: does the revised plan (current mix + variant + pack-size change, as applicable) look sufficient to reach ₹100 Cr or not? This is shown as a clear yes/no/uncertain flag with the reasoning laid out underneath it, not buried in a spreadsheet.
This whole flow should be saved as a "₹100 Cr Feasibility Record" per sub-segment, so leadership can see the full reasoning trail — current mix, gap, variant considered, pack-size considered, final call — in one place instead of having to reconstruct it from memory.
21.4 Market-Share Growth Attribution — New SKU vs. Organic Growth
What was asked: When a competitor brand's market share is increasing, the platform should help the analyst understand whether that increase is coming from a new SKU the brand recently launched (especially one in the same space GCPL is eyeing as whitespace) — or whether it's just general, broad-based growth across the brand's existing portfolio.
What this means for the product: This directly extends the whitespace engine (Section 9). For any brand showing rising market share within a category or bucket, the platform should:
Pull that brand's SKU-level revenue trend over time (from the cleaned Helium-10 history) and split it into two views: revenue from SKUs that existed at the start of the period, versus revenue from SKUs launched during the period.
If a meaningful share of the brand's growth is coming from a newly launched SKU — particularly one sitting in a bucket the platform has already flagged as a GCPL whitespace candidate — surface this clearly as a flag: "This whitespace may already be getting contested by [brand]'s new SKU."
If the growth is spread fairly evenly across the brand's existing SKUs, label it as "organic/broad-based growth" instead, since that says something different about the category (the whole segment is growing) versus a specific product bet paying off.
Show both the absolute revenue numbers and the percentage split, so the analyst isn't just told "new SKU" or "organic" but can see the actual weight of each.
This turns whitespace flagging from a static snapshot into something that also tells the analyst whether an opportunity is still genuinely open or already being moved into by a competitor.
21.5 Category-of-the-Future Indicators and Right to Win
What was asked: Identify 2–3 indicators that signal whether a category is "the category of the future," using both absolute numbers and indexed/normalized figures. Also assess whether GCPL actually has the right to win in that category.
What this means for the product:
Category-of-the-future indicators. The platform should maintain a small, configurable set of 2–3 indicators (for example: category growth rate, search/interest trend momentum from Google Trends, and new-brand entry rate) that are calculated for every category. Each indicator should be shown two ways — as an absolute number (e.g., category grew ₹40 Cr this year) and as an index relative to a baseline (e.g., category growth is running at 1.6x the average FMCG e-commerce category). Showing both matters: an absolute number alone can look big just because the category is already large, while an index alone can hide the fact that a "fast-growing" category is still tiny in absolute terms. Because the exact indicators may change over time, they should live in a configurable settings table rather than being hard-coded.
Right to win. This stays a structured, mostly manual assessment rather than something the system scores automatically — the platform's job is to make sure it's asked consistently and captured in one place, not to make the call itself. The platform should provide a simple structured form per category covering: does GCPL have relevant manufacturing/supply capability already, does GCPL have brand equity or distribution reach that's relevant to this category, and are there any GCPL-specific barriers (regulatory, capex, category unfamiliarity) that a new entrant wouldn't face. This should sit next to the category-of-the-future indicators on the same screen, so the two questions — "is this a good category?" and "can GCPL actually win it?" — are always looked at together rather than one being answered without the other.
21.6 Category Landscape — External Data, Price/Grammage Grid, and Search Trends by Target Group
What was asked: Build out the category landscape using as much external data as possible. Clarify the price and grammage grid. Show all the search-trend data for the specific target group the product is meant to launch into, and be clear on "why are we doing this" for that target group.
What this means for the product:
External data. Beyond Helium-10/GobbleCube, the platform should have a dedicated space to attach external market-research inputs — analyst reports, industry publications, or manually researched figures — with the source and date always recorded. This isn't meant to be automatically scraped; it's meant to give the category landscape view credibility beyond just marketplace sales data, so the analyst has one place to pull all of this together rather than scattering it across separate files.
Price and grammage grid. This builds directly on the bucketing work already described in Section 9. The platform should present a clear grid (price on one axis, grammage on the other) showing where GCPL's current products sit, where competitor products sit, and where the gaps are. This should be visual and easy to read at a glance — a table or heatmap, not a raw data dump — since it's meant to make the "where's the gap" conversation with leadership easy.
Search trends by target group. Google Trends data (already being pulled per Section 7) should be filterable and presented specifically by the target consumer group the product is meant to serve, not just as one blended category-wide number. For example, if the target group is "new mothers" or "Gen Z skincare users," the trend view should reflect search behavior relevant to that group specifically, wherever that level of segmentation is available.
The "why" narrative. Alongside the data, the platform should include a short structured field where the analyst states, in plain language, why this target group and this category combination makes sense — the underlying consumer need or shift being addressed. This keeps the landscape view from being just numbers and charts; it forces the reasoning to be written down and attached to the data that supports it.
21.7 Whitespace in Three Horizons — Here-and-Now, Mid-Term, Long-Term
What was asked: Break whitespace down into three parts — here and now, mid-term, and long-term — and show the trend from the past two years.
What this means for the product: Every whitespace candidate the platform flags (Section 9) should be tagged with one of three time horizons, so leadership can immediately tell which opportunities are ready to act on versus which ones are still building:
Here-and-Now: whitespace that's real today — clear market demand, clear GCPL gap, no major barriers to launching quickly.
Mid-Term: whitespace that's emerging — the signal is there (rising search interest, early competitor entries, growing Reddit conversation) but isn't fully proven yet, and would need 12–24 months of groundwork.
Long-Term: whitespace that's more speculative — early signals only, likely tied to the 2030 category mix projection (Section 21.1) rather than current data, and would need sustained investment before it's actionable.
For each horizon, the platform should show a simple two-year trend line (using the historical Helium-10 revenue data and Google Trends history already being collected) so the analyst can see whether the underlying signal has been building steadily, spiking recently, or is flat — rather than just showing a single current-state number. This trend view is what separates "Here-and-Now" from "Mid-Term" in practice: a bucket with a strong two-year upward trend and no GCPL presence today is a much stronger Here-and-Now case than one that just started showing signal in the last month.
This three-horizon tagging should appear directly on the whitespace output (Section 9 and Section 11's dashboard) as a simple label or color-coded tag on each finding, so it's visible at a glance rather than requiring a separate report.
21.8 System Suggestion Logic — How the Platform Suggests Answers Instead of Leaving Blank Fields
Why this section exists: Every judgment-call item in Section 21 (the 2030 mix, whether a variant is needed, whether to change pack size, the category-of-the-future rating, right to win, and horizon tagging) still needs a human to make the final call. But instead of showing the analyst a blank box and saying "you figure it out," the system should do the first pass itself — look at the data it already has, work out a reasonable suggested answer, show that suggestion with the reasoning behind it in plain words, and then let the analyst either accept it, edit it, or throw it out completely. Think of it like a form that's already filled in with a best guess, with a note underneath saying "here's why I guessed this," and two buttons: "Looks right" or "Let me change it."
This subsection explains, for the developer, exactly how each suggestion should be generated — step by step, with no assumed background knowledge — plus the two-value rule that must be followed everywhere a suggestion appears, and the extra database tables needed to support it.
The Golden Rule: Two Values, Never One
For every single field described below, the system must never overwrite what the analyst typed with its own suggestion, and it must never show only its own suggestion as if it were fact. Every one of these fields needs two separate values stored side by side, forever:
`system_suggested_value` — what the platform calculated on its own, plus a short plain-English reason for it. This value is set automatically by the backend and the analyst cannot directly type into it.
`analyst_final_value` — what the human actually decided, after looking at the suggestion. This starts out empty. The interface should offer a one-click "Accept suggestion" button that copies the suggested value into this field, or the analyst can type their own answer directly into this field instead, overwriting or ignoring the suggestion entirely.
Both values must always be visible on screen at the same time — the suggestion should never disappear once the analyst makes a choice, because leadership reviewing the category later needs to see "the system thought X, but the analyst decided Y, and here is why." Every screen showing a suggested field should also show a timestamp and the name of whoever last touched the `analyst_final_value`, exactly the way version history works elsewhere in this platform (see Section 13, "Important Schema Design Principles").
Now, here is exactly how each individual suggestion should be built.
21.8.1 Suggesting the 2030 Mix Projection (feeds Section 21.1)
Goal: Instead of showing the analyst a completely empty table to fill in for 2025, a mid-point year, and 2030, pre-fill it with a first-draft number so they only need to correct it, not build it from scratch.
Step-by-step logic the backend should run:
Take the category's current total e-commerce TAM for this year — this number already exists from the TAM Computation Engine (Section 21's parent Section 3).
Take the confirmed CAGR or growth percentage for this category — this also already exists from the Growth Sourcing step (Section 4). If more than one growth figure exists (say, a 2-year CAGR and a separate 3–5 year growth trend), use the longer-range figure here, since we are projecting many years out, not just one or two.
Apply that growth percentage repeatedly, one year at a time, starting from this year's TAM, all the way out to 2030. This is the same math as compound interest: multiply this year's number by (1 + growth rate), then multiply that result by (1 + growth rate) again for the next year, and keep repeating until you reach 2030. Store the resulting number for each year along the way, not just the final 2030 figure, so the mid-point year is already available too.
Take the current channel split (how much of the category's business today is offline vs. total e-commerce vs. quick-commerce specifically) — this can be read from the existing TAM breakdown, since the platform already separately tracks Marketplace TAM and Q-comm TAM (Section 3, Steps 3–4).
Keep that same channel split percentage steady across all the projected years, unless the analyst later says otherwise. In other words, the first-draft suggestion assumes today's mix of offline vs. e-commerce vs. quick-commerce stays the same shape, just growing in total size. This is a deliberately simple starting assumption — it is not meant to be clever, just a reasonable first draft that saves the analyst from starting with a blank grid.
Write a one-sentence explanation to store alongside the suggested numbers, for example: "Suggested by extending this year's TAM at the confirmed growth rate through 2030, keeping today's channel mix constant." This sentence should appear directly under the suggested numbers on screen so the analyst instantly understands where the guess came from.
Show this suggested table to the analyst. They can now either accept it as-is, or edit individual cells (for example, if they have an external report saying quick-commerce specifically will grow faster than the rest of the category, they can manually raise just that portion) and save their own corrected version into `analyst_final_value`.
21.8.2 Suggesting Whether a Variant Is Needed (feeds Section 21.3, Step 2)
Goal: Instead of asking the analyst to eyeball the numbers and decide "do we need a new variant," the system should do the arithmetic itself and hand over a suggested yes/no answer with the actual rupee gap shown.
Step-by-step logic the backend should run:
Take the "current mix projection" figure that Section 21.3, Step 1 already calculates — this is what GCPL's existing SKU mix in this sub-segment is realistically expected to earn.
Subtract that figure from ₹100 Cr. If the current mix projection is, say, ₹62 Cr, the gap is ₹38 Cr.
If the gap is zero or negative (meaning the current mix is already projected to reach or exceed ₹100 Cr), the suggested answer is "No, a new variant does not appear to be needed," and the gap shown is ₹0.
If the gap is a positive number, the suggested answer is "Yes, a new variant is likely needed," and the exact gap amount is shown in the suggestion, for example: "Suggested: Yes — current mix falls short of ₹100 Cr by approximately ₹38 Cr."
This suggestion is intentionally simple — it does not try to guess what the variant should be or whether it will actually work. It only answers the narrow question "is there a shortfall that a variant would need to cover." The analyst is still the one who decides what kind of variant, and whether it is realistic.
Store this suggested answer and the calculated gap amount, and show an "Accept suggestion" button next to it, exactly as described in the Golden Rule above.
21.8.3 Suggesting Whether Pack Size Should Change (feeds Section 21.3, Step 3)
Goal: Automatically flag if the current pack size looks unprofitable compared to competitors, using data the platform already collected for the price/grammage grid in Section 9 and Section 21.6.
Step-by-step logic the backend should run:
Look up GCPL's current SKU(s) in this sub-segment inside the price/grammage bucket data that Section 9's whitespace engine already built.
For GCPL's SKU, calculate its price per gram (or price per unit of grammage) — this is just the selling price divided by the pack size in grams.
Do the same calculation for every competitor SKU sitting in the same price/grammage bucket as GCPL's SKU.
Line up all of these price-per-gram numbers from lowest to highest, and find the middle value (the median) of the competitor group.
Compare GCPL's price-per-gram number to that competitor median.
If GCPL's price-per-gram is meaningfully lower than the competitor median (meaning GCPL is effectively giving away more product for less money than competitors, a sign of an unprofitable pack size), the suggested answer is "Yes, consider a larger pack size," along with a sentence such as "Suggested: GCPL's current pack is priced lower per gram than the competitor median in this bucket, which may indicate an unprofitable pack size." The exact percentage gap versus the median should also be shown.
If GCPL's price-per-gram is in line with or above the competitor median, the suggested answer is "No, current pack size appears reasonably priced," with the comparison numbers shown for transparency.
Exactly how much lower counts as "meaningfully lower" (for example, more than 10% below the median) should be a configurable setting stored in the same admin settings table already described in Section 3, Step 2 for the Flipkart TAM multiplier — not a fixed number buried in code, since the business may want to adjust this threshold over time.
21.8.4 Suggesting the Category-of-the-Future Rating (feeds Section 21.5)
Goal: Turn the 2–3 raw indicator numbers already being tracked (Section 21.5) into one simple suggested rating — High, Medium, or Low potential — so the analyst does not have to mentally combine several numbers themselves every time.
Step-by-step logic the backend should run:
Take each of the 2–3 configured indicators for this category (for example: category growth rate, search-trend momentum index, and new-brand entry rate), which the platform is already calculating per Section 21.5.
For each indicator, check where its indexed value falls against simple, configurable cutoff bands stored in the admin settings table — for example, an index above 1.5x the baseline counts as "strong," between 0.8x and 1.5x counts as "moderate," and below 0.8x counts as "weak." These cutoff numbers should be easy for a business user to change later without needing a developer, exactly like the other thresholds in this PRD (Section 15, Maintainability).
Count how many of the 2–3 indicators land in the "strong" band.
Apply a simple rule: if most of the indicators are "strong," the suggested overall rating is "High potential." If most are "moderate," the suggested rating is "Medium potential." If most are "weak," the suggested rating is "Low potential." This rule (what counts as "most," and what happens on a tie) should also be a configurable setting, not hard-coded, so the business can adjust how strict or lenient the rating logic is.
Show the suggested rating together with a small breakdown table listing each of the 2–3 indicators and which band it fell into, so the analyst can see exactly why the system landed on that overall suggestion rather than just seeing a single word with no explanation.
The analyst can accept the suggested rating as-is, or override it with their own rating and a short note explaining why they disagreed — this note should be saved so leadership can see when and why a human overruled the system's rating.
21.8.5 Suggesting the Right-to-Win Answer (feeds Section 21.5)
Goal: Give the analyst a starting-point suggestion for whether GCPL has the right to win, based on whether GCPL is already active in similar spaces — while being very clear that this is only a first-pass hint, since right-to-win genuinely needs human business judgment.
Step-by-step logic the backend should run:
Look at GCPL's existing product catalog (the same internal data already referenced for "current GCPL e-commerce business" in Section 5) and check whether GCPL already sells products in the same broad category, or in a closely related sub-segment, format, or ingredient space as the one being evaluated.
If GCPL already has an active, meaningful presence in a closely related space, the suggested answer leans toward "Likely Yes," with the specific existing product(s) named as the reasoning — for example: "Suggested: Likely Yes — GCPL already manufactures and distributes [existing product] in an adjacent sub-segment, suggesting relevant capability and distribution reach already exist."
If GCPL has no presence anywhere close to this category, the suggested answer leans toward "Unclear — needs manual review," rather than guessing "No," because the system genuinely does not have enough information to rule it out — it only knows what GCPL currently sells, not GCPL's manufacturing capabilities, capital availability, or strategic appetite for a completely new space. This is a deliberate design choice: the system should never suggest a confident "No" on right-to-win purely from an absence of matching products, since that could unfairly discourage a genuinely good opportunity.
This suggestion only ever pre-fills the first part of the right-to-win form (the "relevant capability/distribution" question). The other parts of the right-to-win form described in Section 21.5 — regulatory barriers, capex needs, category unfamiliarity — are left blank for the analyst to fill in manually every time, since the system has no reliable data source for those at all. The developer should not try to auto-suggest answers for those fields.
21.8.6 Suggesting the Horizon Tag — Here-and-Now / Mid-Term / Long-Term (feeds Section 21.7)
Goal: Automatically pre-tag each whitespace finding with a suggested horizon, using the two-year trend data the platform is already collecting, so the analyst is checking a suggested tag rather than deciding from a completely blank dropdown every single time.
Step-by-step logic the backend should run:
For the whitespace finding being tagged, pull its two-year history of both Helium-10 revenue data and Google Trends search-interest data — this history is already being collected per Section 21.7's own requirement to show a two-year trend line.
Measure how steep and how recent the upward movement is in that two-year window. In plain terms: has this bucket been climbing steadily for most of the two years, or did it only start climbing in the last couple of months, or has it barely moved at all?
Also check whether GCPL already has zero or very low presence in this bucket today, and whether there are any known launch barriers already recorded elsewhere in the platform (for example, a right-to-win concern flagged in Section 21.5 for the same category).
Apply this suggested tagging rule:
If the trend has been climbing steadily across most of the two-year window, GCPL's presence is low today, and there are no major flagged barriers, suggest "Here-and-Now" — this is presented as ready to act on quickly.
If the trend shows a real but more recent uptick (for example, meaningful growth only in the last 6–12 months of the two-year window) and the signal looks like it is still forming rather than already proven, suggest "Mid-Term" — the note should say something like "Suggested: Mid-Term — signal has strengthened over the past several months but is not yet a sustained two-year trend."
If the trend is flat or only just barely starting to appear at the very end of the two-year window, with little history to back it up, suggest "Long-Term" — the note should mention that this looks more speculative and may be better understood alongside the 2030 mix projection from Section 21.1.
As with every other suggestion in this section, show the suggested horizon tag plus the plain-English reason on screen, with an "Accept suggestion" button, and let the analyst freely change it to a different horizon if their own judgment disagrees.
The exact cutoffs used above (what counts as "steady across most of the window" versus "only recent," and so on) should be configurable settings, not fixed numbers in the code, following the same principle used everywhere else business rules appear in this PRD.
Additional Data Model Requirement for Suggestions
To support everything described above, the data model in Section 13 needs one more table:
`system_suggestions` — stores, for every suggested field across Section 21 (2030 mix cells, variant-needed flag, pack-size flag, category-of-the-future rating, right-to-win first-pass answer, and horizon tags), the following columns: which category and which specific finding/field this suggestion belongs to; the `system_suggested_value`; the plain-English reasoning text shown to the analyst; the exact inputs and thresholds used to generate the suggestion, so it can be explained or debugged later; a timestamp of when the suggestion was generated; the `analyst_final_value`; whether the analyst accepted the suggestion as-is or overrode it; and, if overridden, an optional short note from the analyst on why.
This table should follow the same versioning approach already used for `threshold_evaluations` and `audit_logs` (Section 13) — nothing here gets silently overwritten, and there should always be a full trail showing what the system suggested, what the human decided, and when.
Additional Architecture Note for Suggestions
The "Strategic Layer Service" already introduced in Section 12's architecture table is where all of the suggestion logic above should live. This keeps the suggestion-generation code in one place, separate from the core TAM/whitespace calculation engines, so that if the business wants to change how suggestions are generated later (new rules, new cutoffs, or even a smarter model down the line), a developer only needs to touch this one service rather than searching through the whole codebase.
---
Note: This document was prepared in a markdown editor; a trailing "Markdown syntax guide" section present in the original file (standard boilerplate from that tool, unrelated to this PRD) has been removed in this version.

this is the PRD made for the project we are going to do, always remeber this, you dont have get out of scope of this, okay, go though this and confirm me, I will give you further instructions