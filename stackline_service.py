"""
Stackline Keyword Traffic & MoM Growth Analysis Service.
Parses Stackline export files (.csv and .xlsx), applies traffic threshold filtering,
computes MoM growth and partial-month anomalies, generates a beautifully formatted 4-tab Excel workbook,
runs automated Data Quality & Insight Flags (Checks 1-8), and prepares structured data for interactive website charts.
"""
import os
import io
import statistics
from collections import Counter
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import requests

REQUIRED_COLUMNS = [
    "Retailer Name", "Keyword", "Week Ending",
    "Organic Traffic", "Paid Traffic", "Other Traffic", "Total Traffic", "Ad Spend"
]

def analyze_stackline_file(file_bytes: bytes, filename: str, min_threshold: float = 3000.0) -> dict:
    """
    Parses Stackline export file, filters by min_threshold, runs 8 automated data audit checks,
    generates 4-tab Excel workbook, and returns metrics for UI visualization.
    """
    # 1. Load File into DataFrame
    if filename.lower().endswith('.csv'):
        content = file_bytes.decode('utf-8', errors='replace')
        df = pd.read_csv(io.StringIO(content))
    elif filename.lower().endswith('.xlsx') or filename.lower().endswith('.xls'):
        df = pd.read_excel(io.BytesIO(file_bytes), sheet_name=0)
    else:
        raise ValueError("Please upload a .csv or .xlsx file exported from Stackline.")

    if df.empty:
        raise ValueError("The uploaded file contains no data rows.")

    # Normalize Column Headers (match by name, ignore case/extra spaces)
    col_mapping = {}
    for col in df.columns:
        clean_name = str(col).strip()
        col_mapping[clean_name.lower()] = col

    missing_cols = []
    resolved_cols = {}
    for req in REQUIRED_COLUMNS:
        req_lower = req.lower()
        if req_lower in col_mapping:
            resolved_cols[req] = col_mapping[req_lower]
        else:
            # Fuzzy match
            found = None
            for c_lower, c_orig in col_mapping.items():
                if req_lower in c_lower or c_lower in req_lower:
                    found = c_orig
                    break
            if found:
                resolved_cols[req] = found
            else:
                missing_cols.append(req)

    if missing_cols:
        raise ValueError(f"Missing required Stackline columns: {', '.join(missing_cols)}")

    # Standardize column names in DataFrame
    df = df.rename(columns={v: k for k, v in resolved_cols.items()})

    original_count = len(df)

    # CHECK 6: Duplicate Row Check (before filtering)
    dup_subset = ['Keyword', 'Week Ending', 'Retailer Name']
    dup_count = int(df.duplicated(subset=[c for c in dup_subset if c in df.columns], keep='first').sum())
    
    # Deduplicate original df for safety
    df = df.drop_duplicates(subset=[c for c in dup_subset if c in df.columns], keep='first')

    # Convert Week Ending to Datetime & Month Label (YYYY-MM)
    try:
        df['Week Ending_dt'] = pd.to_datetime(df['Week Ending'], format='mixed', dayfirst=True, errors='coerce')
    except Exception:
        df['Week Ending_dt'] = pd.to_datetime(df['Week Ending'], errors='coerce')

    df = df.dropna(subset=['Week Ending_dt'])
    df['Week Ending'] = df['Week Ending_dt'].dt.strftime('%Y-%m-%d')
    df['Month'] = df['Week Ending_dt'].dt.strftime('%Y-%m')

    # Convert numeric columns safely
    num_cols = ["Organic Traffic", "Paid Traffic", "Other Traffic", "Total Traffic", "Ad Spend"]
    for c in num_cols:
        df[c] = pd.to_numeric(df[c], errors='coerce').fillna(0)

    # 2. Filter out rows below threshold
    df_filtered = df[df['Total Traffic'] >= min_threshold].copy()
    filtered_count = len(df_filtered)

    if filtered_count == 0:
        return {
            "status": "empty",
            "original_filename": filename,
            "original_count": original_count,
            "filtered_count": 0,
            "min_threshold": min_threshold,
            "message": f"No keywords in this file meet the minimum traffic threshold of {int(min_threshold):,}. Try lowering the threshold and re-uploading."
        }

    # Identify [other traffic] rows
    df_filtered['is_other'] = df_filtered['Keyword'].astype(str).str.strip().str.lower() == '[other traffic]'

    # Sort months chronologically
    sorted_months = sorted(df_filtered['Month'].unique())

    # Calculate Month-on-Month Category Growth & Partial Month Detection
    monthly_summary = []
    weeks_per_month_counts = {}

    for month in sorted_months:
        m_df = df_filtered[df_filtered['Month'] == month]
        weeks_count = m_df['Week Ending_dt'].nunique()
        weeks_per_month_counts[month] = weeks_count

        total_incl = m_df['Total Traffic'].sum()
        total_excl = m_df[~m_df['is_other']]['Total Traffic'].sum()

        monthly_summary.append({
            "month": month,
            "weeks_count": int(weeks_count),
            "total_traffic_incl": float(total_incl),
            "total_traffic_excl": float(total_excl)
        })

    # Determine typical (mode) weeks count
    all_week_counts = [m["weeks_count"] for m in monthly_summary]
    counts_freq = Counter(all_week_counts)
    max_freq = max(counts_freq.values())
    mode_candidates = [val for val, count in counts_freq.items() if count == max_freq]
    typical_weeks = max(mode_candidates) if mode_candidates else 4

    # Compute MoM growth percentages
    partial_months = []
    for i, m_data in enumerate(monthly_summary):
        # Flag partial month if weeks < typical_weeks
        is_partial = m_data["weeks_count"] < typical_weeks
        m_data["is_partial"] = is_partial
        if is_partial:
            partial_months.append(m_data)

        if i == 0:
            m_data["mom_growth_incl"] = None
            m_data["mom_growth_excl"] = None
            m_data["mom_growth_incl_pct_str"] = "N/A (first month)"
            m_data["mom_growth_excl_pct_str"] = "N/A (first month)"
        else:
            prev_incl = monthly_summary[i-1]["total_traffic_incl"]
            prev_excl = monthly_summary[i-1]["total_traffic_excl"]

            g_incl = ((m_data["total_traffic_incl"] - prev_incl) / prev_incl) if prev_incl > 0 else 0.0
            g_excl = ((m_data["total_traffic_excl"] - prev_excl) / prev_excl) if prev_excl > 0 else 0.0

            m_data["mom_growth_incl"] = round(g_incl, 4)
            m_data["mom_growth_excl"] = round(g_excl, 4)
            m_data["mom_growth_incl_pct_str"] = f"{g_incl*100:+.1f}%"
            m_data["mom_growth_excl_pct_str"] = f"{g_excl*100:+.1f}%"

    # Compute Top 10 Keywords (excl. [other traffic])
    df_kw_only = df_filtered[~df_filtered['is_other']]
    top_kw_group = df_kw_only.groupby('Keyword')['Total Traffic'].sum().reset_index()
    top_kw_sorted = top_kw_group.sort_values(by='Total Traffic', ascending=False).head(10)

    top_10_list = []
    for idx, r in enumerate(top_kw_sorted.itertuples()):
        top_10_list.append({
            "rank": idx + 1,
            "keyword": str(r.Keyword),
            "total_traffic": float(r._2)
        })

    # Build Month-by-Month Traffic Breakdown for Top 10 Keywords
    top_10_keywords_set = [item["keyword"] for item in top_10_list]
    top10_monthly_data = []
    for kw in top_10_keywords_set:
        kw_df = df_kw_only[df_kw_only['Keyword'] == kw]
        monthly_vals = {}
        for month in sorted_months:
            m_traffic = float(kw_df[kw_df['Month'] == month]['Total Traffic'].sum())
            monthly_vals[month] = m_traffic
        top10_monthly_data.append({
            "keyword": kw,
            "months": monthly_vals
        })

    min_date_str = df_filtered['Week Ending_dt'].min().strftime('%Y-%m-%d')
    max_date_str = df_filtered['Week Ending_dt'].max().strftime('%Y-%m-%d')

    # =========================================================================
    # AUTOMATED DATA AUDIT CHECKS (CHECKS 1 TO 8)
    # =========================================================================
    data_flags = []

    # CHECK 1: Partial Month Check
    for pm in partial_months:
        flag_msg = f"{pm['month']} contains data for only {pm['weeks_count']} week(s) versus the typical {typical_weeks} weeks/month elsewhere in this dataset. Its growth number is a partial-month artefact, not a genuine change in demand, and should be read with that caveat."
        data_flags.append(flag_msg)

    # CHECK 2: Missing Week Check
    min_dt = df_filtered['Week Ending_dt'].min()
    max_dt = df_filtered['Week Ending_dt'].max()
    if pd.notnull(min_dt) and pd.notnull(max_dt):
        expected_seq = pd.date_range(start=min_dt, end=max_dt, freq='7D')
        actual_seq = set(df_filtered['Week Ending_dt'].dt.strftime('%Y-%m-%d'))
        for exp_date in expected_seq:
            d_str = exp_date.strftime('%Y-%m-%d')
            if d_str not in actual_seq:
                data_flags.append(f"Week ending {d_str} is missing from the uploaded data.")

    # CHECK 3: Sudden Spike or Drop Check (> +50% or < -50% MoM)
    for i in range(1, len(monthly_summary)):
        m_curr = monthly_summary[i]
        g_excl = m_curr.get("mom_growth_excl")
        if g_excl is not None:
            pct_val = g_excl * 100
            if pct_val > 50.0:
                data_flags.append(f"{m_curr['month']} shows an unusually large increase of +{pct_val:.1f}% versus the prior month — worth checking whether this reflects a real market event (e.g., a sale event, a stockout, a new competitor launch) or a data issue.")
            elif pct_val < -50.0:
                data_flags.append(f"{m_curr['month']} shows an unusually large decrease of {pct_val:.1f}% versus the prior month — worth checking whether this reflects a real market event (e.g., a sale event, a stockout, a new competitor launch) or a data issue.")

    # CHECK 4: Single-Appearance Keyword Check (Top 10 Keywords)
    for item in top_10_list:
        kw = item["keyword"]
        kw_df = df_kw_only[df_kw_only['Keyword'] == kw]
        unique_weeks = kw_df['Week Ending_dt'].nunique()
        if unique_weeks == 1:
            data_flags.append(f"'{kw}' only appears in the data for a single week — its total traffic number is driven by one spike, not sustained demand, so treat its rank with caution.")

    # CHECK 5: Zero-Traffic-But-Spend Check
    zero_trf_spend_count = int(((df_filtered['Total Traffic'] == 0) & (df_filtered['Ad Spend'] > 0)).sum())
    if zero_trf_spend_count > 0:
        data_flags.append(f"{zero_trf_spend_count} rows show ad spend with zero resulting traffic — may indicate wasted spend or a tracking gap, worth a closer look.")

    # CHECK 6: Duplicate Row Check
    if dup_count > 0:
        data_flags.append(f"{dup_count} duplicate keyword/week/retailer combinations were found in the uploaded file and only counted once in this analysis — please confirm the export wasn't double-counted at the source.")

    # CHECK 7: New-Entrant Keyword Check
    half_idx = len(sorted_months) // 2
    first_half_months = set(sorted_months[:half_idx])
    second_half_months = set(sorted_months[half_idx:])

    if first_half_months and second_half_months:
        first_half_name = f"first half ({sorted_months[0]} to {sorted_months[half_idx-1]})"
        second_half_name = f"second half ({sorted_months[half_idx]} to {sorted_months[-1]})"

        for item in top_10_list:
            kw = item["keyword"]
            kw_df = df_kw_only[df_kw_only['Keyword'] == kw]
            h1_trf = kw_df[kw_df['Month'].isin(first_half_months)]['Total Traffic'].sum()
            h2_trf = kw_df[kw_df['Month'].isin(second_half_months)]['Total Traffic'].sum()

            if h1_trf == 0 and h2_trf > 0:
                data_flags.append(f"'{kw}' had no measurable traffic in the first half of the period but grew to rank in the Top 10 by the second half — this looks like a newly emerging search term worth watching.")
            elif h2_trf == 0 and h1_trf > 0:
                data_flags.append(f"'{kw}' had no measurable traffic in the second half of the period but ranked in the Top 10 due to first-half volume — this looks like a fading search term worth watching.")

    # CHECK 8: AI-Generated Insight Flags (with Graceful Fallback)
    ai_flags = _fetch_ai_insight_flags(monthly_summary, top_10_list, data_flags)
    data_flags.extend(ai_flags)

    # Build 4-Tab Excel Workbook
    wb = _build_excel_workbook(
        df_filtered=df_filtered,
        monthly_summary=monthly_summary,
        top_10_list=top_10_list,
        top10_monthly_data=top10_monthly_data,
        sorted_months=sorted_months,
        data_flags=data_flags,
        original_count=original_count,
        min_threshold=min_threshold,
        typical_weeks=typical_weeks,
        min_date_str=min_date_str[:7],
        max_date_str=max_date_str[:7]
    )

    excel_io = io.BytesIO()
    wb.save(excel_io)
    excel_bytes = excel_io.getvalue()

    base_name = filename.rsplit('.', 1)[0]
    output_filename = f"{base_name}_Analysis.xlsx"

    return {
        "status": "success",
        "original_filename": filename,
        "analysis_filename": output_filename,
        "original_count": original_count,
        "filtered_count": filtered_count,
        "min_threshold": min_threshold,
        "typical_weeks": typical_weeks,
        "min_date": min_date_str,
        "max_date": max_date_str,
        "monthly_summary": monthly_summary,
        "partial_months": partial_months,
        "top_10_keywords": top_10_list,
        "top10_monthly_data": top10_monthly_data,
        "sorted_months": sorted_months,
        "data_flags": data_flags,
        "excel_bytes": excel_bytes
    }


def _fetch_ai_insight_flags(monthly_summary, top_10_list, existing_flags):
    """
    Attempts to fetch AI analyst insights from Anthropic API (Claude Haiku).
    Includes robust graceful fallback if API key missing, offline, or request fails.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return ["AI-generated insight check was unavailable for this run."]

    try:
        prompt = f"""You are a senior FMCG/e-commerce category analyst.
Review the following category search traffic data:

Monthly Summary:
{monthly_summary}

Top 10 Keywords:
{top_10_list}

Already Flagged Issues:
{existing_flags}

Provide 2 to 4 concise, high-value plain-English observations about category trends, keyword concentration, or seasonality.
Do NOT restate existing numbers already in the table. Do NOT repeat any issues already flagged above.
If there are no additional meaningful insights, return an empty array.

Return ONLY a JSON list of strings, e.g.: ["Observation 1", "Observation 2"]
"""
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
        payload = {
            "model": "claude-3-haiku-20240307",
            "max_tokens": 300,
            "messages": [{"role": "user", "content": prompt}]
        }
        res = requests.post("https://api.anthropic.com/v1/messages", json=payload, headers=headers, timeout=4)
        if res.status_code == 200:
            content_text = res.json()["content"][0]["text"]
            import json
            parsed = json.loads(content_text)
            if isinstance(parsed, list):
                return [str(x) for x in parsed if str(x).strip()]
    except Exception as e:
        print(f"Notice: Anthropic AI insight call gracefully bypassed ({e}).")

    return ["AI-generated insight check was unavailable for this run."]


def _build_excel_workbook(df_filtered, monthly_summary, top_10_list, top10_monthly_data, sorted_months,
                          data_flags, original_count, min_threshold, typical_weeks, min_date_str, max_date_str):
    wb = openpyxl.Workbook()
    # Remove default sheet
    wb.remove(wb.active)

    # Styles
    font_family = "Arial"
    dark_blue_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name=font_family, size=10, bold=True, color="FFFFFF")
    title_font = Font(name=font_family, size=13, bold=True, color="1F4E78")
    data_font = Font(name=font_family, size=10)
    data_font_bold = Font(name=font_family, size=10, bold=True)
    note_font = Font(name=font_family, size=9, italic=True, color="595959")
    
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )

    # -------------------------------------------------------------
    # TAB 1: Filtered Data
    # -------------------------------------------------------------
    ws1 = wb.create_sheet(title="Filtered Data")
    ws1.views.sheetView[0].showGridLines = True
    ws1.freeze_panes = "A2"

    headers1 = ["Retailer Name", "Keyword", "Week Ending", "Organic Traffic", "Paid Traffic", "Other Traffic", "Total Traffic", "Ad Spend", "Month"]
    ws1.append(headers1)

    for col_idx in range(1, len(headers1) + 1):
        cell = ws1.cell(row=1, column=col_idx)
        cell.fill = dark_blue_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    export_cols = ["Retailer Name", "Keyword", "Week Ending", "Organic Traffic", "Paid Traffic", "Other Traffic", "Total Traffic", "Ad Spend", "Month"]
    for row in df_filtered[export_cols].itertuples(index=False):
        week_end_val = row[2].strftime('%Y-%m-%d') if hasattr(row[2], 'strftime') else str(row[2])
        row_vals = [
            str(row[0]),       # Retailer Name
            str(row[1]),       # Keyword
            week_end_val,      # Week Ending
            int(row[3]),       # Organic
            int(row[4]),       # Paid
            int(row[5]),       # Other
            int(row[6]),       # Total
            float(row[7]),     # Ad Spend
            str(row[8])        # Month
        ]
        ws1.append(row_vals)

        row_num = ws1.max_row
        for col_idx in range(1, len(row_vals) + 1):
            c = ws1.cell(row=row_num, column=col_idx)
            c.font = data_font
            c.border = thin_border

            # Number formatting
            if col_idx in [4, 5, 6, 7]:
                c.number_format = "#,##0"
                c.alignment = Alignment(horizontal="right")
            elif col_idx == 8:
                c.number_format = "#,##0.00"
                c.alignment = Alignment(horizontal="right")
            elif col_idx in [3, 9]:
                c.alignment = Alignment(horizontal="center")

    # Add Note Row at bottom
    note_row_idx = ws1.max_row + 3
    note_text1 = f"Note: Rows filtered to Total Traffic >= {int(min_threshold):,}. {len(df_filtered):,} of {original_count:,} rows met this threshold. '[other traffic]' is Amazon's unattributed traffic bucket, not a real search keyword — excluded from the Top 10 Keywords ranking on the 'Top 10 Keywords' tab, but retained here for completeness."
    ws1.merge_cells(start_row=note_row_idx, start_column=1, end_row=note_row_idx, end_column=9)
    note_cell1 = ws1.cell(row=note_row_idx, column=1, value=note_text1)
    note_cell1.font = note_font

    _auto_fit_columns(ws1)

    # -------------------------------------------------------------
    # TAB 2: Monthly Category Growth
    # -------------------------------------------------------------
    ws2 = wb.create_sheet(title="Monthly Category Growth")
    ws2.views.sheetView[0].showGridLines = True
    ws2.freeze_panes = "A4"

    # Title
    ws2.cell(row=1, column=1, value="Month-on-Month Category Search Growth (Total Traffic)").font = title_font

    headers2 = [
        "Month",
        "Total Traffic (incl. 'other traffic')",
        "MoM Growth %",
        "Total Traffic (keyword-only, excl. 'other traffic')",
        "MoM Growth % (keyword-only)"
    ]

    for col_idx, h in enumerate(headers2, start=1):
        c = ws2.cell(row=3, column=col_idx, value=h)
        c.fill = dark_blue_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for m in monthly_summary:
        row_vals = [
            m["month"],
            m["total_traffic_incl"],
            m["mom_growth_incl"] if m["mom_growth_incl"] is not None else "N/A (first month)",
            m["total_traffic_excl"],
            m["mom_growth_excl"] if m["mom_growth_excl"] is not None else "N/A (first month)"
        ]
        ws2.append(row_vals)

        row_num = ws2.max_row
        ws2.cell(row=row_num, column=1).alignment = Alignment(horizontal="center")

        for col_idx in range(1, 6):
            c = ws2.cell(row=row_num, column=col_idx)
            c.font = data_font
            c.border = thin_border

            if col_idx in [2, 4]:
                c.number_format = "#,##0"
                c.alignment = Alignment(horizontal="right")
            elif col_idx in [3, 5]:
                if isinstance(c.value, (int, float)):
                    c.number_format = "+0.0%;-0.0%;0.0%"
                    c.alignment = Alignment(horizontal="right")
                else:
                    c.alignment = Alignment(horizontal="center")

    # Add Partial Month & Recommended Read Notes below table
    note_start_row = ws2.max_row + 2
    
    partial_months = [m for m in monthly_summary if m.get("is_partial")]
    if partial_months:
        partial_sentences = [
            f"{m['month']} contains data for only {m['weeks_count']} week(s) versus the typical {typical_weeks} weeks/month elsewhere in this dataset."
            for m in partial_months
        ]
        combined_partial_str = " ".join(partial_sentences)
        partial_note_text = f"Note: {combined_partial_str} Its growth number is a partial-month artefact, not a genuine change in demand, and should be read with that caveat (or excluded from trend interpretation)."
        
        ws2.merge_cells(start_row=note_start_row, start_column=1, end_row=note_start_row, end_column=5)
        c_part = ws2.cell(row=note_start_row, column=1, value=partial_note_text)
        c_part.font = note_font
        note_start_row += 1

    rec_note_text = "Recommended read: use the keyword-only columns (excluding the '[other traffic]' bucket) for the genuine category search trend."
    ws2.merge_cells(start_row=note_start_row, start_column=1, end_row=note_start_row, end_column=5)
    c_rec = ws2.cell(row=note_start_row, column=1, value=rec_note_text)
    c_rec.font = note_font

    _auto_fit_columns(ws2)

    # -------------------------------------------------------------
    # TAB 3: Top 10 Keywords
    # -------------------------------------------------------------
    ws3 = wb.create_sheet(title="Top 10 Keywords")
    ws3.views.sheetView[0].showGridLines = True
    ws3.freeze_panes = "A4"

    title3 = f"Top 10 Keywords by Total Traffic ({min_date_str} to {max_date_str}, excl. '[other traffic]')"
    ws3.cell(row=1, column=1, value=title3).font = title_font

    headers3 = ["Rank", "Keyword", "Total Traffic (sum across all weeks)"]
    for col_idx, h in enumerate(headers3, start=1):
        c = ws3.cell(row=3, column=col_idx, value=h)
        c.fill = dark_blue_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for item in top_10_list:
        row_vals = [item["rank"], item["keyword"], item["total_traffic"]]
        ws3.append(row_vals)

        row_num = ws3.max_row
        c_rank = ws3.cell(row=row_num, column=1)
        c_rank.alignment = Alignment(horizontal="center")
        c_rank.font = data_font_bold
        c_rank.border = thin_border

        c_kw = ws3.cell(row=row_num, column=2)
        c_kw.font = data_font
        c_kw.border = thin_border

        c_tot = ws3.cell(row=row_num, column=3)
        c_tot.font = data_font_bold
        c_tot.number_format = "#,##0"
        c_tot.alignment = Alignment(horizontal="right")
        c_tot.border = thin_border

    _auto_fit_columns(ws3)

    # -------------------------------------------------------------
    # TAB 4: Top 10 MoM Breakdown
    # -------------------------------------------------------------
    ws_mom = wb.create_sheet(title="Top 10 MoM Breakdown")
    ws_mom.views.sheetView[0].showGridLines = True
    ws_mom.freeze_panes = "B4"

    title_mom = f"Top 10 Keywords — Month-by-Month Traffic ({min_date_str} to {max_date_str})"
    ws_mom.cell(row=1, column=1, value=title_mom).font = title_font

    # Headers: Keyword | Month1 | Month2 | ... | Total
    mom_headers = ["Keyword"] + list(sorted_months) + ["Total"]
    for col_idx, h in enumerate(mom_headers, start=1):
        c = ws_mom.cell(row=3, column=col_idx, value=h)
        c.fill = dark_blue_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    green_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    red_fill = PatternFill(start_color="FCE4EC", end_color="FCE4EC", fill_type="solid")

    for kw_data in top10_monthly_data:
        row_vals = [kw_data["keyword"]]
        total = 0
        for month in sorted_months:
            val = kw_data["months"].get(month, 0)
            row_vals.append(val)
            total += val
        row_vals.append(total)
        ws_mom.append(row_vals)

        row_num = ws_mom.max_row
        # Style keyword column
        c_kw = ws_mom.cell(row=row_num, column=1)
        c_kw.font = data_font_bold
        c_kw.border = thin_border

        # Style month columns with conditional coloring
        prev_val = None
        for col_idx in range(2, len(sorted_months) + 2):
            c = ws_mom.cell(row=row_num, column=col_idx)
            c.font = data_font
            c.number_format = "#,##0"
            c.alignment = Alignment(horizontal="right")
            c.border = thin_border
            cur_val = c.value or 0
            if prev_val is not None and prev_val > 0:
                if cur_val > prev_val:
                    c.fill = green_fill
                elif cur_val < prev_val:
                    c.fill = red_fill
            prev_val = cur_val

        # Style total column
        c_total = ws_mom.cell(row=row_num, column=len(mom_headers))
        c_total.font = data_font_bold
        c_total.number_format = "#,##0"
        c_total.alignment = Alignment(horizontal="right")
        c_total.border = thin_border

    # Note
    note_row = ws_mom.max_row + 2
    note_text = "Green cells indicate growth vs. the prior month; red cells indicate decline. '[other traffic]' is excluded."
    ws_mom.merge_cells(start_row=note_row, start_column=1, end_row=note_row, end_column=len(mom_headers))
    ws_mom.cell(row=note_row, column=1, value=note_text).font = note_font

    _auto_fit_columns(ws_mom)

    # -------------------------------------------------------------
    # TAB 5: Data Flags
    # -------------------------------------------------------------
    ws4 = wb.create_sheet(title="Data Flags")
    ws4.views.sheetView[0].showGridLines = True
    ws4.freeze_panes = "A2"

    c_flag_hdr = ws4.cell(row=1, column=1, value="Flag")
    c_flag_hdr.fill = dark_blue_fill
    c_flag_hdr.font = header_font
    c_flag_hdr.alignment = Alignment(horizontal="center", vertical="center")

    if data_flags:
        for flag in data_flags:
            ws4.append([flag])
            r_idx = ws4.max_row
            c = ws4.cell(row=r_idx, column=1)
            c.font = data_font
            c.border = thin_border
    else:
        ws4.append(["No data-quality flags were found in this file."])
        c = ws4.cell(row=2, column=1)
        c.font = data_font
        c.border = thin_border

    _auto_fit_columns(ws4)

    return wb


def _auto_fit_columns(ws):
    """Calculates auto-width for all columns in a worksheet."""
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if type(cell).__name__ == 'MergedCell':
                continue
            val_str = str(cell.value or '')
            if val_str:
                max_len = max(max_len, len(val_str))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)
