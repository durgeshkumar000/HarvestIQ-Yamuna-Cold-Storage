# Solution Design Document — Potato Storage and Market Analytics

| Item | Details |
|---|---|
| Client | Yamuna Cold Storage and Agro Pvt. Ltd. |
| Project | LogicVeda — Market Analytics |
| Prepared by | Kushagra Tyagi |
| Version | 0.3 — Draft for client review |
| Draft date | 15 December 2026 |
| Approval status | Pending |
| Date sent to client | Not yet sent — enter actual date after submission |

## 1. Business objective and scope

Determine whether purchasing and storing potatoes during the client's historical analysis period was financially worthwhile, after accounting for storage charges and weight loss. Compare purchases and sales with the Agra mandi benchmark applicable to the transaction date and potato size. Deliver traceable calculations, clean analytical tables, an interactive dashboard and a business report.

The initial scope is historical descriptive analytics. Forecasting, automated purchase/sale recommendations and additional integrations are outside this draft unless required by the full brief. The precise analysis period, source layouts and final report formats must be verified against the BRD and client responses.

## 2. Data flow

- **Input files:** Twelve monthly client ledger files (actual formats and layouts to be verified), plus historical Agra mandi potato minimum, modal and maximum price records from Agmarknet.
- **Cleaning steps:** Preserve raw files; standardise column names, dates, potato-size labels, quantities, weight and price units; check missing values and duplicates; validate transactions and mandi records; link purchases to sales/storage and join the appropriate same-day mandi benchmark; flag unresolved rows rather than inventing values.
- **Output tables:** Clean purchase, sale, mandi-price, storage/lot and profitability tables in Parquet, queryable through DuckDB, with a validation-issues table and dashboard/report-ready summaries.

Proposed flow: Raw files → Python ingestion and validation → Clean Parquet tables → DuckDB analytical views → Streamlit dashboard and business report.

## 3. Proposed tables and grain

These are proposed logical schemas, not claims about the columns already present in the ledger. Map the actual source columns after inspecting the first data slice. Retain source file, source row and relevant original identifiers for traceability.

| Table | Grain / key | Proposed fields |
|---|---|---|
| `purchases` | One purchase ledger line; `purchase_id` | date, lot_id (if available), size, bags, weight_kg, purchase_amount_rs, source_file, source_row |
| `sales` | One sale ledger line; `sale_id` | date, lot_id (if available), size, bags, weight_kg, sale_amount_rs, source_file, source_row |
| `mandi_prices` | One approved benchmark per date for Agra potato market (after resolving variety/grade) | date, market, commodity, variety, min_price_rs_per_quintal, modal_price_rs_per_quintal, max_price_rs_per_quintal, source |
| `storage_lots` | One lot or lot-month if inventory changes | lot_id, size, entry_date, exit_date (nullable), opening_bags, closing_bags, initial_weight_kg, actual_exit_weight_kg (if known), chargeable_bag_months, storage_cost_rs |
| `lot_sale_allocations` | One purchase-lot-to-sale allocation | allocation_id, purchase_id, sale_id, allocated_purchase_cost_rs, allocated_initial_weight_kg, allocated_storage_cost_rs, allocated_sale_revenue_rs, allocation_method |
| `profitability` | One matched sale allocation; aggregate via views | allocation_id, size, purchase_date, sale_date, purchase_price_per_quintal, sale_price_per_quintal, purchase_benchmark, sale_benchmark, weight_loss_kg, storage_cost_rs, net_profit_rs, margin_pct, benchmark_status |
| `validation_issues` | One issue per record/rule | issue_id, source_file, source_row, rule, severity, reason, resolution_status |

Open inventory is tracked separately and not treated as realised revenue. The allocation table prevents counting the full cost of a purchase more than once when a lot is sold in parts. If the ledger has no reliable lot links, obtain approval for a matching/allocation policy before calculating lot-level profitability. Do not assume FIFO without approval.

## 4. Business rules and measures

### 4.1 Confirmed rules from the visible client instructions

- Use Agra mandi prices for the day of each purchase and each sale.
- Gulla → maximum mandi price; Medium → modal mandi price; Kirri → minimum mandi price.
- Storage costs ₹28 per bag per month.
- Potatoes lose weight each month during storage; evaluate storage outcomes after weight loss and storage charges.

### 4.2 Proposed calculations

Normalise weight to kilograms and market prices to rupees per quintal (1 quintal = 100 kg). Validate units against original source records before converting. Use actual transaction amounts where available and avoid rounding intermediate calculations.

| Measure | Definition |
|---|---|
| Purchase price (₹/quintal) | Purchase amount ÷ purchase weight in kg × 100 |
| Sale price (₹/quintal) | Sale revenue ÷ actual sold weight in kg × 100 |
| Purchase price advantage (₹/quintal) | Applicable purchase-day mandi price − actual purchase price |
| Sale price advantage (₹/quintal) | Actual sale price − applicable sale-day mandi price |
| Storage cost (₹) | 28 × chargeable bag-months; for constant bag count, 28 × bags × chargeable months |
| Weight loss (kg) | Initial weight allocated to sold quantity − actual corresponding exit weight, after accounting for any other inventory movements |
| Weight loss (%) | Weight loss ÷ initial allocated weight × 100 |
| Realised net profit after storage (₹) | Allocated actual sale revenue − allocated purchase cost − allocated storage cost − other approved costs, if applicable |
| Net margin (%) | Realised net profit ÷ actual sale revenue × 100 |
| Return on cost (%) | Realised net profit ÷ total allocated included cost × 100 |
| Immediate-sale benchmark (proposed) | Initial allocated weight in kg ÷ 100 × purchase-day mandi price, less purchase cost and any approved immediate-sale costs |
| Incremental storage benefit (proposed) | Realised net profit after storage − hypothetical immediate-sale benchmark profit |

A positive purchase/sale price advantage is favourable. Positive realised profit indicates that the matched sale recovered the included costs. Positive incremental storage benefit indicates that holding outperformed the proposed same-day market-price scenario; this is a counterfactual benchmark, not an observed alternative sale. Confirm this comparison with the client before using it as the final decision rule. Report totals as sums of matched amounts, and ratios of total amounts rather than simple averages of row percentages. Zero or unavailable denominators produce unavailable measures, not zero by default.

### 4.3 Weight loss treatment

Prefer actual net sold/exit weight and actual sale revenue when available. If actual exit weight is unavailable, use a model only after the client confirms the monthly loss percentage, whether it is compounded or linear, and how partial months are handled. For example, if compounded loss at rate `r` is approved for `m` whole months, estimated remaining weight is `initial_weight_kg * (1 - r)**m` (`r` expressed as a decimal). This is not a confirmed client rule. Label estimates separately from actuals. Do not subtract a separate weight-loss penalty from revenue that already reflects reduced sold weight; that would double count the loss.

### 4.4 Decision Log – Deduction Order

1. Calculate weight loss using initial weight and actual sold/exit weight.
2. Calculate sale revenue using actual reduced sold weight.
3. Deduct purchase cost from sale revenue.
4. Deduct chamber/storage cost (₹28 per bag per month).
5. The remaining amount is the realised net profit.

**Weight loss must not be deducted twice when it is already reflected in the actual sold weight and sale revenue.**

### 4.5 Missing benchmarks and unresolved transactions

Join benchmarks on the exact transaction date and approved market/commodity/variety and size mapping. If the required benchmark is missing or ambiguous, flag it and leave the comparison unavailable pending client guidance. Keep otherwise valid actual profit calculations separate from benchmark-dependent measures. Do not silently substitute a nearby date or price.

## 5. Data quality and validation checks

| Check | Expected handling |
|---|---|
| Source completeness | Log files received, missing periods, input row counts and processing status. |
| Required fields and data types | Flag missing/invalid transaction dates, sizes, amounts, quantities and source keys. |
| Duplicates | Identify repeated source rows or transaction keys; review legitimate repeated transactions before exclusion. |
| Unit consistency | Verify bag weights and price units; convert only known units. |
| Quantity and chronology | Validate positive transaction quantities, nonnegative prices/costs, and sale/exit not before linked purchase/entry. Handle reversals separately if present. |
| Market-price order | Validate minimum ≤ modal ≤ maximum; flag missing or inconsistent quotes. |
| Join cardinality | Confirm at most one approved mandi benchmark per transaction; flag unmatched records and prevent duplicated amounts. |
| Unmatched rows | Keep all unmatched rows in the data and flag them for review. Do not drop or silently exclude any unmatched rows. |
| Lot allocations | Allocated weights, purchase costs, storage costs and revenue reconcile to source totals without double counting. |
| Inventory balance | Reconcile opening stock, receipts, sales, losses, other approved movements and closing stock; flag impossible balances. |
| Ledger reconciliation | Compare monthly purchase and sales totals to raw ledgers; record any exclusion, difference and reason. |
| Formula tests | Verify size mapping, storage charges, weight-loss handling, zero denominators and partial sales against hand-worked fixtures. |
| Reproducibility | Re-running the same inputs and rules produces the same analytical output; preserve issue logs. |

Blocking issues prevent publication of affected measures until resolved or explicitly accepted by the client. Report issue counts, unmatched benchmark rates and the coverage of profitability figures; never silently discard data. Agree reconciliation tolerances and acceptance thresholds with the client.

### Illustrative first-slice calculation (synthetic test, not client data)

Assume one lot contains 10 bags and 500 kg purchased for ₹10,000. It is stored for two chargeable whole months, all bags remain chargeable, and actual sold weight is 480 kg. Actual sale revenue is ₹12,000. Assume no additional costs solely for this test.

| Expected output | Value |
|---|---:|
| Storage cost | ₹560 |
| Weight loss | 20 kg (4%) |
| Realised net profit | ₹1,440 |
| Net margin | 12% |

If the applicable purchase-day mandi price were ₹2,100/quintal, the hypothetical immediate-sale profit before other costs would be ₹500, and incremental storage benefit would be ₹940. These figures are only a formula test; they are not actual project findings or an assumed monthly loss rate.

## 6. Dashboard and reporting design

Proposed Streamlit dashboard: a summary showing purchase cost, sales revenue, storage expense, realised net profit, margin and weight loss; transaction-level actual vs mandi price comparisons by date and size; monthly and size-wise profitability; matched vs unmatched coverage and unresolved data issues. Include incremental storage benefit only after the benchmark methodology is approved. Filters: date range, potato size and lot where available. Display units, calculation definitions, included costs and actual/estimated status. Provide clean analytical table exports and a business report summarising findings, coverage, limitations and conclusions. Confirm final report formats with the brief/client.

### 6.1 Previous-Year Loss Reporting — Evidence-Based Findings

The final business report must present findings based on the available purchase records, sale records and Agra mandi price data.

The report must not pre-determine or attribute the previous year's loss primarily to market conditions or early purchasing. It must objectively analyse the recorded purchase prices, sale prices and mandi price movements.

Agra mandi arrivals figures obtained from the public source must be included as contextual information alongside the purchase, sale and mandi price analysis. They must provide market context and must not be treated as proof of a cause of loss on their own.

All conclusions must follow the available data and verified calculations. Any limitations or missing information must be clearly disclosed.

The client's separate covering note, prepared by Mr. Suresh Agarwal, will accompany the final report. The analytical findings section will remain focused on verified data and does not need to address or interpret the views expressed in that covering note.

## 7. Technical implementation and first data slice

Proposed stack from the starter kit: Python 3.11+, pandas (or Polars), Pandera (or Great Expectations), Parquet, DuckDB, Streamlit and Git/GitHub. Final library choices are subject to team agreement. No machine learning is needed for these historical calculations unless required by the brief.

The first data slice is a small, agreed subset of ledger and matching mandi records, ideally containing one traceable purchase–storage–sale example and size/benchmark coverage as available. Use it to inspect source layouts, establish column mappings, validate joins and hand-check calculations. Record coverage, reconciliation results and issues in the repository. The synthetic example above is a unit test, not a substitute for the real first data slice. Do not scale ingestion, finalise analytics across all twelve months or implement beyond the agreed first slice until client approval or written permission is recorded.

## 8. Open decisions before full build

Confirm against the full BRD and existing client answers first. Ask only unresolved questions through the team's nominated point of contact.

1. Exact analysis period, ledger column layouts, data units and bag-weight conventions.
2. Monthly weight-loss rate(s), calculation method, actual weight availability and partial-month rules.
3. Storage charging rules for partial months, changing bag counts and partial sales.
4. Purchase-to-sale/lot matching method, inventory treatment and cost allocation for split sales.
5. Applicable additional costs, whether taxes are included and how returns/adjustments are handled.
6. Agmarknet variety/grade selection, duplicate quotes and policy for missing same-day prices.
7. Whether immediate-sale benchmarking is required to judge the value of storage, and the approved comparison methodology.
8. Required report formats, dashboard scope, acceptance thresholds and exact first-slice boundary.

## 9. Acceptance and approval gate

Proposed technical acceptance: the first slice is reproducible, source amounts and allocations reconcile within agreed tolerances, size-to-mandi mapping is verified, all key formulas have passing test examples, and material exceptions are visible. The final dashboard/report must explain both realised profit and the agreed storage-worthwhile measure (if required), with transparent data coverage and limitations. The final business report must present previous-year findings objectively, following the purchase, sale and Agra mandi price records, with Agra mandi arrivals figures from the public source included as context, as specified in Section 6.1. The client's separate covering note must accompany the report but remain distinct from the analytical findings.

| Approval tracking item | Status |
|---|---|
| Design document in repository | Pending — commit and record link |
| Repository link / commit | Not yet recorded |
| Client submission date and channel | Not yet sent |
| First-slice validation | Pending team execution |
| Team informed to pause beyond first slice | Not yet confirmed — record team message |
| Client written approval / permission | Pending — record date and reference when received |
| Build beyond first slice | Not authorised by this draft; team must observe approval gate |

Only the designated team contact should send the consolidated design for review. Update the approval log after actual submission and retain the client's written response. Revise this document for requested changes and obtain approval or written permission before expanding the build.
