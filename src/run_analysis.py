"""Run the CRM hygiene checks: detail files to results/, scorecard, and charts to images/.

Run: python src/run_analysis.py   (generates the synthetic data first if needed)
"""
from pathlib import Path
import sys
import duckdb
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sys as _sys
_sys.path.insert(0, str(Path(__file__).parent))
import brand_style as brand

ROOT = Path(__file__).resolve().parents[1]
DATA, SQL, RES, IMG = ROOT / "data", ROOT / "sql", ROOT / "results", ROOT / "images"
HIGHLIGHT, GREY, INK, MUTED = brand.PROJECT["crm-data-hygiene-audit"], brand.CONTEXT, brand.INK, brand.MUTED

CHECKS = [
    # file stem, area, label, denominator, what it breaks
    ("01_duplicate_contacts", "Duplicates", "Duplicate contacts", "contacts", "Double-counted leads, emails sent twice, split activity history"),
    ("02_duplicate_companies", "Duplicates", "Duplicate companies", "companies", "Two owners on one account, broken account reporting"),
    ("03_unassociated_contacts", "Associations", "Contacts not linked to their company", "contacts", "Missing from account views, routing and company reporting"),
    ("04_customer_stage_without_purchase", "Lifecycle", "'Customer' with no purchase", "customer_stage", "Inflated customer counts; real prospects excluded from sales"),
    ("05_sales_stage_without_owner", "Ownership", "SQLs and opportunities with no owner", "sales_stage", "Nobody accountable for follow-up"),
    ("06_missing_lead_source", "Required fields", "Contacts with no lead source", "contacts", "Pipeline cannot be credited to a channel"),
    ("07_mql_follow_up", "Routing", "MQLs not contacted within 24 hours", "mqls", "Slower follow-up, lower conversion"),
    ("08_stale_open_deals", "Pipeline", "Stale open deals", "open_deals", "Forecast includes pipeline nobody is working"),
    ("09_deals_missing_amount", "Required fields", "Deals with no amount", "deals", "Left out of pipeline value and forecast"),
    ("10_unrouted_product_qualified", "Routing", "Product-qualified accounts with no sales owner", None, "Expansion revenue left to chance"),
    ("12_personalization_fallback", "Personalization", "Email recipients whose industry or role would show a placeholder", "email_audience",
     "Customers see \"Other\" or a gap where their industry or role should be"),
]


def load():
    if not (DATA / "contacts.csv").exists():
        sys.path.insert(0, str(Path(__file__).parent))
        import generate_data
        generate_data.main()
    if not (DATA / "company_profiles.csv").exists():
        sys.path.insert(0, str(Path(__file__).parent))
        import generate_profiles
        generate_profiles.main()
    con = duckdb.connect()
    for t in ["companies", "contacts", "deals", "workspaces", "company_profiles", "contact_profiles"]:
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv_auto('{DATA / (t + '.csv')}')")
    return con


def scorecard(con):
    RES.mkdir(exist_ok=True)
    totals = dict(con.execute((SQL / "99_record_totals.sql").read_text()).fetchall())
    heavy = con.execute("SELECT COUNT(*) FROM workspaces WHERE active_users_30d >= 6 AND recordings_30d >= 25").fetchone()[0]
    rows, details = [], {}
    for stem, area, label, denom, why in CHECKS:
        df = con.execute((SQL / f"{stem}.sql").read_text()).df()
        df.to_csv(RES / f"{stem}.csv", index=False)
        details[stem] = df
        n = len(df)
        if stem == "07_mql_follow_up":
            n = int((df.follow_up_status != "4. Contacted within 24 hours").sum())
        base = heavy if stem.startswith("10") else totals[denom]
        rows.append({"check": stem[:2], "area": area, "issue": label, "records_affected": n,
                     "records_checked": base, "rate_pct": round(100 * n / base, 1), "what_it_breaks": why})
    sc = pd.DataFrame(rows)
    sc.to_csv(RES / "scorecard.csv", index=False)
    stale = details["08_stale_open_deals"]
    extra = {
        "open_pipeline": totals["open_pipeline"],
        "stale_pipeline": int(stale.amount.sum()),
        "stale_deals": len(stale),
        "product_qualified_accounts": heavy,
        "unrouted_pqls": len(details["10_unrouted_product_qualified"]),
    }
    pf = details["12_personalization_fallback"]
    by_source = con.execute("""SELECT COALESCE(lead_source, '(no source)') AS lead_source, COUNT(*) AS recipients
                               FROM contacts WHERE lifecycle_stage IN ('subscriber', 'lead', 'marketingqualifiedlead', 'customer')
                               GROUP BY 1""").df().set_index("lead_source")
    by_source["with_placeholder"] = pf.groupby("lead_source").size()
    by_source = by_source.fillna(0).astype(int)
    by_source["placeholder_pct"] = (100 * by_source.with_placeholder / by_source.recipients).round(1)
    by_source = by_source.sort_values("placeholder_pct", ascending=False)
    by_source.to_csv(RES / "personalization_by_source.csv")
    shows_other = int(pf.problem.str.contains('"Other"').sum())
    extra.update({
        "email_audience": totals["email_audience"],
        "personalization_placeholders": len(pf),
        "placeholder_shows_other": shows_other,
        "placeholder_blank": len(pf) - shows_other,
        "signup_share_of_placeholders": round(by_source.loc["product_signup", "with_placeholder"] / len(pf), 3),
    })
    pd.Series(extra).to_csv(RES / "headline_numbers.csv", header=["value"])
    pql = con.execute((SQL / "11_pql_value.sql").read_text()).df()
    pql.to_csv(RES / "pql_value_at_stake.csv", index=False)
    print(pql.to_string(index=False))
    print(sc.drop(columns="what_it_breaks").to_string(index=False))
    print("\n", pd.Series(extra).to_string())
    print("\n", details["07_mql_follow_up"].follow_up_status.value_counts().sort_index().to_string())
    return sc, details, extra


def chart_mql(df):
    counts = df.follow_up_status.value_counts()
    short = {"No owner": "No owner", "Owner, never": "Owner, no contact", "Contacted after": "Contacted late",
             "Contacted within": "Contacted on time"}
    rows = []
    for k, label in short.items():
        n = sum(v for s_, v in counts.items() if s_.split(". ")[1].startswith(k))
        rows.append((label, n))
    total = counts.sum()
    fig, ax = brand.chart(height=4.0, label_in=1.6)
    brand.hbar(ax, [r[0] for r in rows], [r[1] for r in rows], {0}, lambda v: f"{v:,}", HIGHLIGHT, room=0.3)
    brand.titles(fig, "4 in 10 marketing leads were never assigned to anyone",
                 f"Follow-up status of {total} marketing-qualified leads (MQLs), against a 24-hour target")
    brand.credit(fig, "Synthetic HubSpot-style CRM export, 20 Nov 2026 snapshot")
    brand.note_after(ax, f"{rows[0][1]:,}", f"{rows[0][1] / total:.0%} of all leads")
    brand.save(fig, IMG / "01_mql_follow_up.png")


def chart_pql(extra):
    total, unrouted = extra["product_qualified_accounts"], extra["unrouted_pqls"]
    fig, ax = brand.chart(height=3.4, label_in=1.6)
    brand.hbar(ax, ["No sales owner", "Worked by sales"], [unrouted / total * 100, (total - unrouted) / total * 100],
               {0}, lambda v: f"{v:.0f}%", HIGHLIGHT, xmax=100,
               sublabels=["and no open deal", "owner or open deal"])
    brand.titles(fig, "Most busy self-serve teams have nobody from sales talking to them",
                 f"{total} busy self-serve accounts (6+ active users, 25+ recordings in 30 days), by sales coverage")
    brand.credit(fig, "Synthetic HubSpot-style CRM export, 20 Nov 2026 snapshot")
    brand.save(fig, IMG / "02_unrouted_product_qualified.png")


def chart_personalization():
    d = pd.read_csv(RES / "personalization_by_source.csv")
    names = {"product_signup": "Product sign-up", "(no source)": "No lead source", "organic_search": "Organic search",
             "paid_social": "Paid social", "webinar": "Webinar", "referral": "Referral", "event": "Event"}
    top = d.lead_source.iloc[0]
    fig, ax = brand.chart(height=5.4, label_in=1.9)
    brand.hbar(ax, [names.get(s_, s_) for s_ in d.lead_source], list(d.placeholder_pct), {0}, lambda v: f"{v:.0f}%", HIGHLIGHT,
               xmax=100, sublabels=[f"{w:,} of {r:,}" for w, r in zip(d.with_placeholder, d.recipients)])
    brand.titles(fig, f"{d.placeholder_pct.iloc[0]:.0f}% of {names.get(top, top).lower()} contacts would get an email with a placeholder",
                 "Email recipients whose industry or job role is \"Other\" or blank, by how the contact first arrived")
    brand.credit(fig, "Synthetic HubSpot-style CRM export, 20 Nov 2026 snapshot")
    brand.save(fig, IMG / "03_personalization_fallback.png")


def main():
    IMG.mkdir(exist_ok=True)
    sc, details, extra = scorecard(load())
    chart_mql(details["07_mql_follow_up"])
    chart_pql(extra)
    chart_personalization()
    print("\ncharts saved to images/")


if __name__ == "__main__":
    main()
