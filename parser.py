"""
parser.py
Turns the messy 'Gaurya Farm Digital Dairy Record' Excel workbook into a
single clean JSON structure the dashboard front-end can render.

The source workbook is a set of Google-Form-style response sheets, so
columns are inconsistently typed (numbers stored as text, stray header
rows, blank rows, free-text where a number is expected). Every extractor
below is defensive: it never trusts a cell's type, and skips a sheet
entirely (returning empty data) rather than crashing the whole parse.
"""
import json
import re
import traceback
from datetime import datetime, date

import pandas as pd


def _to_num(val):
    """Best-effort coercion of a messy cell to a float, else None."""
    if val is None:
        return None
    if isinstance(val, (int, float)):
        if pd.isna(val):
            return None
        return float(val)
    s = str(val).strip().lower()
    if s in ("", "na", "n/a", "nan", "none", "-"):
        return None
    s = re.sub(r"[^\d.\-]", "", s)  # strip 'ltr', 'kg', commas, etc.
    if s in ("", "-", "."):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _to_date(val):
    """Best-effort coercion of a messy cell to an ISO date string."""
    if val is None:
        return None
    if isinstance(val, (datetime, date)):
        try:
            if pd.isna(val):
                return None
        except TypeError:
            pass
        return val.strftime("%Y-%m-%d")
    s = str(val).strip()
    if not s or s.lower() in ("na", "n/a", "nan", "none"):
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    try:
        return pd.to_datetime(s, dayfirst=True, errors="coerce").strftime("%Y-%m-%d")
    except Exception:
        return None


def _clean_cols(df):
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _find_col(df, *keywords):
    """Find the first column whose name contains all given keywords (case-insensitive)."""
    for c in df.columns:
        cl = c.lower()
        if all(k.lower() in cl for k in keywords):
            return c
    return None


def _safe_sheet(xl, name, header=0):
    if name not in xl.sheet_names:
        return None
    try:
        return _clean_cols(xl.parse(name, header=header))
    except Exception:
        return None


def _first_sheet(xl, *names, header=0):
    """Return the first sheet (by exact or stripped name) that exists."""
    for n in names:
        df = _safe_sheet(xl, n, header=header)
        if df is not None:
            return df
    # fall back to a stripped-name match against actual sheet names
    wanted = {n.strip().lower() for n in names}
    for actual in xl.sheet_names:
        if actual.strip().lower() in wanted:
            return _safe_sheet(xl, actual, header=header)
    return None


# ---------------------------------------------------------------------
# Individual sheet extractors
# ---------------------------------------------------------------------

def parse_daily_milk_summary(xl):
    df = _safe_sheet(xl, "Daily Milk Summary")
    if df is None:
        return []
    date_col = _find_col(df, "date")
    morn_col = _find_col(df, "morning", "milk") or _find_col(df, "morning")
    eve_col = _find_col(df, "evening", "milk") or _find_col(df, "evening")
    out = {}
    for _, row in df.iterrows():
        d = _to_date(row.get(date_col)) if date_col else None
        if not d:
            continue
        m = _to_num(row.get(morn_col)) if morn_col else None
        e = _to_num(row.get(eve_col)) if eve_col else None
        if m is None and e is None:
            continue
        rec = out.setdefault(d, {"date": d, "morning": 0.0, "evening": 0.0})
        rec["morning"] += m or 0
        rec["evening"] += e or 0
    rows = sorted(out.values(), key=lambda r: r["date"])
    for r in rows:
        r["total"] = round(r["morning"] + r["evening"], 2)
        r["morning"] = round(r["morning"], 2)
        r["evening"] = round(r["evening"], 2)
    return rows


def parse_sale_milk(xl):
    df = _first_sheet(xl, "Sale Milk ", "Sale Milk")
    if df is None:
        return []
    date_col = _find_col(df, "date")
    sale_col = _find_col(df, "sale", "milk")
    self_col = _find_col(df, "self", "use")
    out = {}
    for _, row in df.iterrows():
        d = _to_date(row.get(date_col)) if date_col else None
        if not d:
            continue
        s = _to_num(row.get(sale_col)) if sale_col else None
        u = _to_num(row.get(self_col)) if self_col else None
        if s is None and u is None:
            continue
        rec = out.setdefault(d, {"date": d, "sale": 0.0, "self_use": 0.0})
        rec["sale"] += s or 0
        rec["self_use"] += u or 0
    rows = sorted(out.values(), key=lambda r: r["date"])
    for r in rows:
        r["sale"] = round(r["sale"], 2)
        r["self_use"] = round(r["self_use"], 2)
    return rows


def parse_master_data(xl):
    df = _safe_sheet(xl, "Master Data")
    if df is None:
        return {"total_cattle": 0, "breed_counts": {}, "type_counts": {},
                "pregnancy_status": {}, "health_status": {}, "lactation_avg": None}
    breed_col = _find_col(df, "breed")
    type_col = _find_col(df, "animal", "type") or _find_col(df, "animall", "type")
    preg_col = _find_col(df, "pregnancy", "status")
    health_col = _find_col(df, "health")
    lact_col = _find_col(df, "lactation")
    id_col = _find_col(df, "cattle", "unique", "id")

    def counts(col):
        if not col:
            return {}
        c = {}
        for v in df[col].dropna():
            s = str(v).strip()
            if not s or s.lower() in ("na", "nan", "none"):
                continue
            s = s.title()  # normalise 'NO'/'No' -> 'No', 'OK'/'Ok' -> 'Ok'
            c[s] = c.get(s, 0) + 1
        return c

    lact_vals = [_to_num(v) for v in df[lact_col]] if lact_col else []
    lact_vals = [v for v in lact_vals if v is not None]
    total = int(df[id_col].dropna().shape[0]) if id_col else int(df.shape[0])

    return {
        "total_cattle": total,
        "breed_counts": counts(breed_col),
        "type_counts": counts(type_col),
        "pregnancy_status": counts(preg_col),
        "health_status": counts(health_col),
        "lactation_avg": round(sum(lact_vals) / len(lact_vals), 2) if lact_vals else None,
    }


def parse_feed_inventory(xl):
    df = _safe_sheet(xl, "Feed Inventory")
    if df is None:
        return []
    name_col = _find_col(df, "feed", "name")
    open_col = _find_col(df, "opening")
    recv_col = _find_col(df, "received")
    used_col = _find_col(df, "used")
    bal_col = _find_col(df, "balance")
    out = []
    for _, row in df.iterrows():
        name = row.get(name_col) if name_col else None
        if not name or str(name).strip().lower() in ("na", "nan", "none", ""):
            continue
        opening = _to_num(row.get(open_col)) if open_col else None
        received = _to_num(row.get(recv_col)) if recv_col else None
        used = _to_num(row.get(used_col)) if used_col else None
        balance = _to_num(row.get(bal_col)) if bal_col else None
        if balance is None:
            balance = (opening or 0) + (received or 0) - (used or 0)
        out.append({
            "name": str(name).strip(),
            "opening": opening or 0,
            "received": received or 0,
            "used": used or 0,
            "balance": round(balance, 2) if balance is not None else 0,
        })
    return out


def parse_dues(xl):
    due_df = _safe_sheet(xl, "Payment Due Report")
    coll_df = _safe_sheet(xl, "Due Collection Report")

    total_due = 0.0
    vendor_due = {}
    if due_df is not None:
        amt_col = _find_col(due_df, "due", "amount")
        vend_col = _find_col(due_df, "vendor")
        for _, row in due_df.iterrows():
            amt = _to_num(row.get(amt_col)) if amt_col else None
            if amt is None:
                continue
            total_due += amt
            v = str(row.get(vend_col)).strip() if vend_col and row.get(vend_col) else "Unknown"
            if v.lower() in ("na", "nan", "none", ""):
                v = "Unknown"
            vendor_due[v] = vendor_due.get(v, 0) + amt

    total_collected = 0.0
    if coll_df is not None:
        amt_col = _find_col(coll_df, "due", "amount", "collected") or _find_col(coll_df, "amount", "collected")
        for _, row in coll_df.iterrows():
            amt = _to_num(row.get(amt_col)) if amt_col else None
            if amt is None:
                continue
            total_collected += amt

    top_vendors = sorted(
        [{"vendor": k, "due": round(v, 2)} for k, v in vendor_due.items() if k != "Unknown"],
        key=lambda x: x["due"], reverse=True
    )[:10]

    return {
        "total_due": round(total_due, 2),
        "total_collected": round(total_collected, 2),
        "top_vendors_due": top_vendors,
    }


def parse_buttermilk(xl):
    df = _safe_sheet(xl, "Buttermilk Sales Summary Report")
    if df is None:
        return []
    date_col = _find_col(df, "date")
    loose_qty = _find_col(df, "loose", "quantity")
    pouch_qty = _find_col(df, "pouch", "quantity")
    out = {}
    for _, row in df.iterrows():
        d = _to_date(row.get(date_col)) if date_col else None
        if not d:
            continue
        lq = _to_num(row.get(loose_qty)) if loose_qty else None
        pq = _to_num(row.get(pouch_qty)) if pouch_qty else None
        if lq is None and pq is None:
            continue
        rec = out.setdefault(d, {"date": d, "loose": 0.0, "pouch": 0.0})
        rec["loose"] += lq or 0
        rec["pouch"] += pq or 0
    rows = sorted(out.values(), key=lambda r: r["date"])
    for r in rows:
        r["loose"] = round(r["loose"], 2)
        r["pouch"] = round(r["pouch"], 2)
    return rows


def parse_ghee(xl):
    df = _first_sheet(xl, "Daily Production Report - Ghee ", "Daily Production Report - Ghee")
    if df is None:
        return []
    date_col = _find_col(df, "date")
    ghee_col = None
    for c in df.columns:
        if c.strip().lower() == "ghee":
            ghee_col = c
            break
    if ghee_col is None:
        ghee_col = _find_col(df, "ghee")
    out = {}
    for _, row in df.iterrows():
        d = _to_date(row.get(date_col)) if date_col else None
        if not d:
            continue
        g = _to_num(row.get(ghee_col)) if ghee_col else None
        if g is None:
            continue
        out[d] = out.get(d, 0) + g
    rows = sorted(({"date": d, "ghee": round(v, 2)} for d, v in out.items()), key=lambda r: r["date"])
    return rows


def parse_disease_counts(xl, sheet_prefix):
    """These sheets have two junk title rows above the real header, so the
    real header is always row index 2 (0-based)."""
    target = None
    for name in xl.sheet_names:
        if name.strip().lower().startswith(sheet_prefix.strip().lower()):
            target = name
            break
    if target is None:
        return {}
    df = _safe_sheet(xl, target, header=2)
    if df is None:
        return {}
    col = _find_col(df, "disease")
    if col is None:
        return {}
    counts = {}
    for v in df[col].dropna():
        s = str(v).strip().rstrip("/").strip()
        # normalise casing/spacing so 'Mestitis' & 'Mastitis' style typos
        # still separate cleanly, just tidy obvious noise
        if not s or s.lower() in ("na", "nan", "none", "") or len(s) > 40:
            continue
        s = s.title()
        counts[s] = counts.get(s, 0) + 1
    top = dict(sorted(counts.items(), key=lambda x: x[1], reverse=True)[:8])
    return top


def parse_pregnancy(xl):
    df = _safe_sheet(xl, "Pregnancy Record")
    if df is None:
        return {}
    status_col = _find_col(df, "status")
    if not status_col:
        return {}
    counts = {}
    for v in df[status_col].dropna():
        s = str(v).strip()
        if not s or s.lower() in ("na", "nan", "none", ""):
            continue
        counts[s] = counts.get(s, 0) + 1
    return counts


# ---------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------

def parse_workbook(filepath):
    """Parse the uploaded workbook and return the full dashboard JSON dict."""
    xl = pd.ExcelFile(filepath)
    result = {"sheets_found": xl.sheet_names, "errors": []}

    steps = [
        ("milk_trend", lambda: parse_daily_milk_summary(xl)),
        ("sales_trend", lambda: parse_sale_milk(xl)),
        ("herd", lambda: parse_master_data(xl)),
        ("feed", lambda: parse_feed_inventory(xl)),
        ("dues", lambda: parse_dues(xl)),
        ("buttermilk_trend", lambda: parse_buttermilk(xl)),
        ("ghee_trend", lambda: parse_ghee(xl)),
        ("cow_disease_counts", lambda: parse_disease_counts(xl, "Cow dieases")),
        ("calf_disease_counts", lambda: parse_disease_counts(xl, "Calf Dieas")),
        ("pregnancy_status", lambda: parse_pregnancy(xl)),
    ]

    for key, fn in steps:
        try:
            result[key] = fn()
        except Exception as e:
            result[key] = [] if key.endswith("_trend") else {}
            result["errors"].append(f"{key}: {e}")
            traceback.print_exc()

    # --- Derived KPIs ---
    milk_trend = result.get("milk_trend", [])
    last7 = milk_trend[-7:] if milk_trend else []
    kpis = {
        "total_cattle": result.get("herd", {}).get("total_cattle", 0),
        "avg_milk_last7": round(sum(r["total"] for r in last7) / len(last7), 2) if last7 else 0,
        "latest_milk_total": milk_trend[-1]["total"] if milk_trend else 0,
        "latest_milk_date": milk_trend[-1]["date"] if milk_trend else None,
        "total_due": result.get("dues", {}).get("total_due", 0),
        "total_collected": result.get("dues", {}).get("total_collected", 0),
        "feed_items_low": sum(1 for f in result.get("feed", []) if f.get("balance", 0) < 100),
    }
    result["kpis"] = kpis
    result["generated_at"] = datetime.now().isoformat()
    return result


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "Gaurya_Farm___Digital_Dairy_Record_2026.xlsx"
    data = parse_workbook(path)
    print(json.dumps(data, indent=2)[:3000])
