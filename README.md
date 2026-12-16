# CRM Data Hygiene Audit: Ferncast

**In one line:** the biggest problem in this customer database wasn't messy data, it was leads and accounts that nobody in sales was assigned to.

A CRM is the system sales and marketing use to track contacts, companies and deals. When it's unreliable, leads get missed and forecasts are wrong. I audited a made-up CRM export for Ferncast, a fictional video and podcast recording app, with eleven checks for common problems, then wrote a cleanup plan.

## What I found

- **Most leads that weren't followed up within a day had never been assigned to anyone.** 69% of marketing leads missed the 24-hour follow-up
- **Two thirds of the busiest self-serve customer teams had nobody in sales talking to them.** That's a missed $84K to $251K a year in new deals
- **Almost half the open sales forecast was stale:** $2.48M of $5.42M had a passed close date or no activity in 30 days
- **Nearly a third of marketing emails would go out with a placeholder.** 1,788 of the 5,671 people on the email list have an industry or job role of "Other" or blank. An email that uses those fields would print "Other" or leave a gap. 1,241 of them are paying customers. Product sign-ups cause more than half, because the sign-up form starts on "Other"
- **Duplicates and missing fields exist but are smaller problems** (under 9% each)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/01_mql_follow_up_dark.png">
  <img alt="4 in 10 marketing leads were never assigned to anyone" src="images/01_mql_follow_up.png">
</picture>

**How to read it:** each bar counts marketing leads by what happened to them. The biggest group (158 of 371) was never assigned to anyone.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/02_unrouted_product_qualified_dark.png">
  <img alt="Most busy self-serve teams have nobody from sales talking to them" src="images/02_unrouted_product_qualified.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/03_personalization_fallback_dark.png">
  <img alt="42% of product sign-up contacts would get an email with a placeholder" src="images/03_personalization_fallback.png">
</picture>

**How to read it:** each bar is one way contacts first arrived. It shows the share whose industry or job role is "Other" or blank, so a personalized email would show a placeholder.

## What I'd do

1. Fix lead routing first, so every lead and active account gets an owner automatically
2. Clean up stale deals so the forecast reflects reality
3. Check personalization fields before every send: people with "Other" or a blank get the general version of the email, and the sign-up form stops starting on "Other"
4. Then tackle duplicates and missing fields, with simple automated rules to keep them from coming back

## Words used here

- **CRM:** the database sales and marketing teams use (HubSpot here)
- **MQL (marketing qualified lead):** a lead marketing thinks is ready for sales
- **Product-qualified account:** a customer team using the free or self-serve product heavily enough that sales should reach out

<details>
<summary><b>The full analysis: method, detail and how to run it</b> (for technical readers)</summary>

## The result

The CRM's biggest problems are routing gaps, not dirty fields. **Most MQLs that missed the 24-hour follow-up SLA were never assigned to anyone**, and **two thirds of the busiest self-serve teams have nobody in sales talking to them**. Meanwhile, 46% of open pipeline is stale, so the forecast is overstated.

## Scorecard

| # | Issue | Affected | Rate |
|---|---|---|---|
| 01 | Likely duplicate contacts | 269 of 6,819 | 3.9% |
| 02 | Likely duplicate companies | 72 of 2,472 | 2.9% |
| 03 | Contacts not linked to their company | 379 of 6,819 | 5.6% |
| 04 | Marked "customer" with no purchase | 57 of 3,957 | 1.4% |
| 05 | SQLs and opportunities with no owner | 200 of 1,148 | 17.4% |
| 06 | Contacts with no lead source | 565 of 6,819 | 8.3% |
| 07 | MQLs not contacted within 24 hours | 254 of 371 | 68.5% |
| 08 | Stale open deals ($2.48M of $5.42M pipeline) | 102 of 222 | 45.9% |
| 09 | Deals with no amount | 31 of 465 | 6.7% |
| 10 | Product-qualified accounts with no sales owner | 93 of 139 | 66.9% |
| 12 | Email recipients whose industry or role would show a placeholder | 1,788 of 5,671 | 31.5% |

Check 12 assumes an email that reads "How {industry} teams use Ferncast" and picks a tip by job role, sent to subscribers, leads, MQLs and customers. Of the 1,788: 615 would print "Other" as the industry, 525 have no industry (including contacts not linked to a company), 485 have no role and 163 a role of "Other". Product sign-ups are 42% affected against 22% to 25% for every other source, and make up 56% of the total. The planted cause is a sign-up form where industry starts on "Other" and job role is optional. Detail: [`results/12_personalization_fallback.csv`](results/12_personalization_fallback.csv) and [`results/personalization_by_source.csv`](results/personalization_by_source.csv). The industry and role fields come from [`src/generate_profiles.py`](src/generate_profiles.py), seeded on its own so checks 01 to 10 are unchanged.

## What fixing it is worth

| Problem | Size of the prize | Basis |
|---|---|---|
| 93 product-qualified accounts with no sales owner | **$84K to $251K a year** in new deals | Median Pro or Business deal ($18,000) x 5 to 15 extra points of conversion if sales works them (planning assumption) |
| 102 stale open deals | **$2.48M** of the $5.42M forecast is unlikely to close as dated | Close date passed or no activity in 30 days |
| 158 MQLs with no owner | 42.6% of MQLs get no follow-up at all | Every one is a lead the business already paid to create |

The routing fixes come first because they are cheap (a few workflows) and sit closest to revenue. Source: [`results/pql_value_at_stake.csv`](results/pql_value_at_stake.csv), from [`sql/11_pql_value.sql`](sql/11_pql_value.sql)

## Recommendations

1. **Fix routing first:** an MQL assignment workflow and a 24-hour SLA alert, so no lead waits without an owner
2. **Surface product-qualified accounts:** sync product usage to company records, flag busy self-serve teams and route them to sales
3. **Clean the forecast:** a stale deal alert, and Amount and Close date required on later deal stages
4. **Stop placeholders reaching customers:** a send-time rule that gives anyone with "Other" or a blank industry or role the general version of the email; no default on the sign-up form's industry picklist; and a weekly count of placeholder records by source
5. **Then fix the foundations:** review and merge duplicates, turn on automatic company association, and make lead source required

Detail in the [cleanup plan](docs/02_cleanup_plan.md) and the [proposed HubSpot workflows](docs/03_hubspot_workflow_specs.md).

## What's in the repo

| File | What it shows |
|---|---|
| [docs/01_findings.md](docs/01_findings.md) | Full scorecard and findings, and what I would check first in a real account |
| [docs/02_cleanup_plan.md](docs/02_cleanup_plan.md) | Fix and prevent actions by week, with owners and 30-day targets |
| [docs/03_hubspot_workflow_specs.md](docs/03_hubspot_workflow_specs.md) | Five workflow designs and three settings changes, with plan requirements noted |
| [docs/04_data_dictionary.md](docs/04_data_dictionary.md) | Fields in the synthetic export |
| [sql/](sql/) | One DuckDB query per check |
| [src/generate_profiles.py](src/generate_profiles.py) | Industry and job role fields used by the personalization check |
| [results/](results/) | The scorecard and a record-level list for every check |

## Reproduce

```bash
pip install -r requirements.txt
python src/generate_data.py   # writes the synthetic CRM export to data/
python src/generate_profiles.py  # adds industry and job role for the personalization check
python src/run_analysis.py    # runs every check, writes results/ and images/
```

## Notes on the approach

- **Duplicates are flagged, not merged.** HubSpot already merges exact email matches, so the duplicates left are the same person under a second email, plus a few different people who share a name. A person reviews each pair
- **Rates, not just counts.** Each check has a clear denominator, so it can be tracked weekly as a data health trend
- **Workflow specs are designs.** They are written against HubSpot's documented features and plan requirements, and would be tested in a sandbox before going live

## Skills shown

CRM data quality, HubSpot data model and workflow design, lead routing and SLA design, product-led growth (PQL) operations, pipeline hygiene, SQL (DuckDB), Python, and process documentation.

</details>
