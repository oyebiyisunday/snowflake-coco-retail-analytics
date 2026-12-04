# Sample profile report

What the `profile-table` skill produces, run on a sample of the lab's synthetic data.

**How this was produced.** Snowflake's lab generator (`seed_data_generator`) was run at reduced scale: 100,000 customers and 500,000 orders instead of 2,000,000 and 50,000,000. The output was loaded into the column types from `REAL-PROJECT.md` step 4. [`profile_local.py`](profile_local.py) then applied steps 3 to 5 of the skill's queries and flag rules locally with DuckDB, standing in for Snowflake. Counts come from that run. Distinct counts are approximate, as the skill states.

**What the run found in the skill.** On the first run, `order_item_id` was flagged "Key not unique". An exact count showed 1,609,915 distinct values in 1,609,915 rows. The approximate count was 4.6% low, which tripped the 98% rule. The skill now confirms every key flag with an exact duplicate count before reporting it (version 1.2.0). The report below is from the corrected skill.

### Profile: customers  (table, 100,000 rows; sampled: no)

| Column | Type | NULLs | NULL % | Distinct (approx) | Min | Max | Notes |
|---|---|---:|---:|---:|---|---|---|
| customer_id | INTEGER | 0 | 0.00% | 99,442 | 1 | 100,000 |  |
| first_name | VARCHAR | 0 | 0.00% | 20 | 4 | 7 | length |
| last_name | VARCHAR | 0 | 0.00% | 19 | 5 | 9 | length |
| email | VARCHAR | 0 | 0.00% | 99,799 | 19 | 24 | length |
| phone | VARCHAR | 0 | 0.00% | 100,521 | 12 | 12 | length |
| address | VARCHAR | 0 | 0.00% | 61,356 | 10 | 20 | length |
| city | VARCHAR | 0 | 0.00% | 15 | 4 | 17 | length |
| state | VARCHAR | 0 | 0.00% | 10 | 2 | 2 | length |
| zip_code | VARCHAR | 0 | 0.00% | 61,624 | 5 | 5 | length |
| registration_date | DATE | 0 | 0.00% | 1,800 | 2021-06-05 | 2026-06-03 |  |
| customer_segment | VARCHAR | 0 | 0.00% | 3 | 5 | 8 | length |

**Top values (low-cardinality columns)**

- `city`: Salt Lake City (6,810), Vail (6,798), Mammoth Lakes (6,748), Boulder (6,721), Tahoe City (6,684), Steamboat Springs (6,679), Portland (6,674), Park City (6,674), Whistler (6,663), Telluride (6,651), Jackson (6,639), Banff (6,610), Breckenridge (6,584), Denver (6,539), Aspen (6,526)
- `customer_segment`: Premium (33,559), Basic (33,247), Standard (33,194)
- `first_name`: Amanda (5,133), Emily (5,117), Lauren (5,115), Kevin (5,082), David (5,081), Matt (5,071), Sarah (5,063), Michael (5,022), Ryan (4,992), Katie (4,985), Jessica (4,971), Nicole (4,960), Tyler (4,958), Chris (4,947), Ashley (4,940), Megan (4,925), Brian (4,925), Josh (4,910), John (4,909), Rachel (4,894)
- `last_name`: Thomas (5,139), Wilson (5,129), Smith (5,074), Martin (5,059), Brown (5,051), Anderson (5,039), Gonzalez (5,032), Miller (5,015), Taylor (5,011), Hernandez (5,002), Davis (5,001), Williams (4,990), Jackson (4,985), Rodriguez (4,981), Jones (4,976), Martinez (4,974), Lopez (4,931), Johnson (4,883), Garcia (4,872), Moore (4,856)
- `state`: BC (10,120), CO (10,099), WY (10,084), OR (10,081), UT (10,014), WA (9,980), MT (9,945), NV (9,926), CA (9,898), ID (9,853)

**Potential data quality issues (2)**

1. [Low] `email`: Unexpected cardinality: distinct ≈ row count (free text or ID stored as text)
2. [Low] `phone`: Unexpected cardinality: distinct ≈ row count (free text or ID stored as text)

### Profile: orders  (table, 500,000 rows; sampled: no)

| Column | Type | NULLs | NULL % | Distinct (approx) | Min | Max | Notes |
|---|---|---:|---:|---:|---|---|---|
| order_id | VARCHAR | 0 | 0.00% | 504,198 | 36 | 36 | length |
| customer_id | INTEGER | 0 | 0.00% | 98,990 | 1 | 100,000 |  |
| order_date | TIMESTAMP | 0 | 0.00% | 499,708 | 2025-06-05 00:00:04 | 2026-06-04 23:57:57 |  |
| order_status | VARCHAR | 0 | 0.00% | 5 | 7 | 10 | length |
| total_amount | DECIMAL(12,2) | 0 | 0.00% | 116,051 | 21.47 | 1566.43 |  |
| discount_percent | DECIMAL(5,2) | 0 | 0.00% | 3,891 | 0.00 | 40.00 |  |
| shipping_cost | DECIMAL(8,2) | 0 | 0.00% | 2,984 | 5.00 | 35.00 |  |

**Top values (low-cardinality columns)**

- `order_status`: Completed (318,435), Shipped (73,965), Processing (49,701), Pending (39,334), Cancelled (18,565)

**Potential data quality issues (0)**

No potential issues found by these checks.

### Profile: order_items  (table, 1,609,915 rows; sampled: no)

| Column | Type | NULLs | NULL % | Distinct (approx) | Min | Max | Notes |
|---|---|---:|---:|---:|---|---|---|
| order_item_id | VARCHAR | 0 | 0.00% | 1,535,596 | 36 | 36 | length |
| order_id | VARCHAR | 0 | 0.00% | 504,198 | 36 | 36 | length |
| product_id | INTEGER | 0 | 0.00% | 10 | 1,001 | 1,010 |  |
| product_name | VARCHAR | 0 | 0.00% | 9 | 9 | 19 | length |
| product_category | VARCHAR | 0 | 0.00% | 4 | 4 | 11 | length |
| quantity | INTEGER | 0 | 0.00% | 3 | 1 | 3 |  |
| unit_price | DECIMAL(10,2) | 0 | 0.00% | 68,581 | 71.99 | 879.99 |  |
| line_total | DECIMAL(12,2) | 0 | 0.00% | 117,750 | 71.99 | 2639.97 |  |

**Top values (low-cardinality columns)**

- `product_category`: Accessories (515,772), Skis (405,854), Snowboards (347,978), Boots (340,311)
- `product_id`: 1001 (202,994), 1002 (202,860), 1004 (174,147), 1003 (173,831), 1006 (170,646), 1005 (169,665), 1008 (129,358), 1010 (129,257), 1007 (128,682), 1009 (128,475)
- `product_name`: Powder Skis (202,994), All-Mountain Skis (202,860), Freeride Snowboard (174,147), Freestyle Snowboard (173,831), Snowboard Boots (170,646), Ski Boots (169,665), Ski Goggles (129,358), Ski Helmet (129,257), Ski Poles (128,682), Snowboard Bindings (128,475)
- `quantity`: 1 (1,484,614), 2 (70,730), 3 (54,571)

Confirmed unique key: `order_item_id`. The approximate count was ~1,535,596 of 1,609,915, so the exact check ran and found 0 duplicates.

**Potential data quality issues (0)**

No potential issues found by these checks.


## Order vs line reconciliation

The check added in `REAL-PROJECT.md` step 4, run on the same sample:

| Orders checked | Orders without items | Orders not matching | Order revenue (`total_amount`) | Item revenue (`line_total`) |
|---:|---:|---:|---:|---:|
| 500,000 | 0 | 499,995 | $247,357,032.43 | $816,248,278.41 |

Each table passes its own profile, but the two do not agree. The generator sets each order's total separately from its items. That is why the category charts in the README do not add up to the revenue total. A per-table profile cannot see this; the cross-table check in the runbook does.
