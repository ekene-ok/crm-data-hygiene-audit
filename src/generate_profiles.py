"""Adds the personalization fields a marketing email uses: company industry and contact job role.

Kept apart from generate_data.py (and seeded separately) so the original ten checks don't change.
Planted problems: the self-serve sign-up form defaults industry to "Other" and makes job role optional,
so product sign-ups carry far more placeholders; imported records have more blanks.

Writes data/company_profiles.csv and data/contact_profiles.csv. Run after src/generate_data.py.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SEED = 23
INDUSTRIES = ["Media and publishing", "Education", "Marketing agency", "Software", "Nonprofit",
              "Healthcare", "Professional services", "Retail"]
ROLES = ["Marketing", "Content", "Founder or owner", "Communications", "Sales", "Operations", "Learning and development"]


def pick(rng, n, values, p_other, p_blank):
    u = rng.random(n)
    out = rng.choice(values, n).astype(object)
    out[u < p_other + p_blank] = "Other"
    out[u < p_blank] = None
    return out


def main():
    rng = np.random.default_rng(SEED)
    companies = pd.read_csv(DATA / "companies.csv")
    contacts = pd.read_csv(DATA / "contacts.csv")

    first = contacts.sort_values("created_at").dropna(subset=["company_id"]).drop_duplicates("company_id")
    signup = companies.company_id.map(first.set_index("company_id").lead_source.eq("product_signup")).fillna(False).to_numpy()
    ind = np.where(signup, pick(rng, len(companies), INDUSTRIES, 0.22, 0.03), pick(rng, len(companies), INDUSTRIES, 0.04, 0.05))
    pd.DataFrame({"company_id": companies.company_id, "industry": ind}).to_csv(DATA / "company_profiles.csv", index=False)

    s = contacts.lead_source.eq("product_signup").to_numpy()
    role = np.where(s, pick(rng, len(contacts), ROLES, 0.06, 0.20), pick(rng, len(contacts), ROLES, 0.02, 0.05))
    pd.DataFrame({"contact_id": contacts.contact_id, "job_role": role}).to_csv(DATA / "contact_profiles.csv", index=False)
    print(f"profiles for {len(companies):,} companies and {len(contacts):,} contacts")


if __name__ == "__main__":
    main()
