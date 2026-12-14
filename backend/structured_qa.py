import os
import re
import pandas as pd

STRUCTURED_EXTENSIONS = {".csv", ".xlsx"}


def load_dataframe(file_path):
    """Load a CSV or Excel (.xlsx) file into a Pandas DataFrame."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".csv":
        return pd.read_csv(file_path)
    if ext == ".xlsx":
        return pd.read_excel(file_path, engine="openpyxl")
    raise ValueError(f"Unsupported structured file type: {ext}")


def inspect_structured_file(file_path):
    """Return schema, row count, sample rows, and numeric summary for a CSV/Excel file."""
    df = load_dataframe(file_path)
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    numeric_summary = {}
    if numeric_cols:
        desc = df[numeric_cols].describe().round(2)
        numeric_summary = desc.to_dict()

    return {
        "row_count": int(len(df)),
        "columns": [str(c) for c in df.columns.tolist()],
        "numeric_columns": [str(c) for c in numeric_cols],
        "sample_rows": df.head(5).fillna("").to_dict(orient="records"),
        "numeric_summary": numeric_summary,
    }


def find_matching_rows(df, query):
    """Find rows in df matching a student name or register number in query (case-insensitive)."""
    if not query or df.empty:
        return df.iloc[0:0]

    tokens = [t.lower() for t in re.findall(r"\b[a-zA-Z0-9_]+\b", query) if len(t) >= 2]
    if not tokens:
        return df.iloc[0:0]

    mask = pd.Series(False, index=df.index)
    for col in df.columns:
        col_str = df[col].astype(str).str.strip().str.lower()
        for tok in tokens:
            # Exact token match or word-boundary match in string columns
            mask = mask | (col_str == tok) | col_str.str.contains(rf"\b{re.escape(tok)}\b", regex=True, na=False)

    return df[mask]


def build_structured_context_and_chart(file_path, original_name, question, fallback_query=None):
    """Compute accurate Pandas aggregations, matching student rows, and Chart.js data."""
    df = load_dataframe(file_path)
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = [c for c in df.columns if c not in numeric_cols]

    summary_lines = [
        f"FILE: {original_name} ({len(df)} rows, {len(df.columns)} columns)",
        f"COLUMNS: {', '.join(str(c) for c in df.columns)}",
    ]

    # 1. Search for matching student row(s) in current question, or fallback_query for follow-ups
    matched_df = find_matching_rows(df, question)
    if matched_df.empty and fallback_query:
        matched_df = find_matching_rows(df, fallback_query)

    chart_data = None
    if not matched_df.empty:
        records_text = matched_df.fillna("").to_string(index=False)
        summary_lines.append(f"MATCHING RECORD(S) FROM {original_name}:\n{records_text}")

        # Analyze first matched row for prioritized subjects & chart
        row = matched_df.iloc[0]
        weak_areas = []
        chart_labels = []
        chart_values = []
        for col in numeric_cols:
            val = row[col]
            if pd.notna(val):
                fval = float(val)
                col_lower = str(col).lower()
                if "reg" in col_lower or "id" in col_lower or "year" in col_lower or "sem" in col_lower:
                    continue
                chart_labels.append(str(col))
                chart_values.append(fval)
                if "att" in col_lower and fval < 75.0:
                    weak_areas.append(f"{col}: {fval}% (below 75% attendance threshold)")
                elif "att" not in col_lower and fval < 60.0:
                    weak_areas.append(f"{col}: {fval} (needs improvement)")

        if weak_areas:
            summary_lines.append("PRIORITIZED AREAS FOR IMPROVEMENT:\n- " + "\n- ".join(weak_areas))

        if chart_labels:
            student_label = str(row[cat_cols[0]]) if cat_cols else "Student"
            chart_data = {
                "type": "bar",
                "title": f"Performance Breakdown: {student_label} ({original_name})",
                "labels": chart_labels,
                "values": chart_values,
            }

    # 2. Overall numeric statistics
    if numeric_cols:
        stats = df[numeric_cols].agg(["count", "mean", "min", "max"]).round(2)
        summary_lines.append(f"DATASET NUMERIC STATISTICS:\n{stats.to_string()}")

    # 3. Fallback dataset-level chart if no student-specific chart was built
    if chart_data is None:
        if cat_cols and numeric_cols:
            group_col = cat_cols[0]
            val_col = numeric_cols[0]
            grouped = df.groupby(group_col)[val_col].mean().round(2).head(12)
            chart_data = {
                "type": "bar",
                "title": f"Average {val_col} by {group_col} ({original_name})",
                "labels": [str(k) for k in grouped.index.tolist()],
                "values": [float(v) for v in grouped.values.tolist()],
            }
        elif numeric_cols:
            val_col = numeric_cols[0]
            vals = df[val_col].head(12).tolist()
            chart_data = {
                "type": "bar",
                "title": f"{val_col} ({original_name})",
                "labels": [f"Row {i+1}" for i in range(len(vals))],
                "values": [float(v) for v in vals],
            }

    return "\n\n".join(summary_lines), chart_data
