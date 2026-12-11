# RiskLens on real data: UCI Online Retail II
Source: UCI Machine Learning Repository, dataset 502 (Chen, 2012), licence CC BY 4.0.
xlsx read time (both sheets, openpyxl): 31s; sheets: {'Year 2009-2010': 525461, 'Year 2010-2011': 541910}
total rows (both sheets): 1,067,371

## Run A: xlsx as uploaded in the app (first sheet only, no changes)
rows: 525,461 | columns: ['Invoice', 'StockCode', 'Description', 'Quantity', 'InvoiceDate', 'Price', 'Customer ID', 'Country']
auto-mapping:
  Quantity         -> quantity         High (0.96)
  Price            -> unit_price       High (0.76)
  InvoiceDate      -> date             Medium (0.65)
  Description      -> transaction_id   Medium (0.65)
  not used: Invoice, StockCode, Customer ID, Country
  [info] 'location' not mapped: using default value 'Main store'.
  [info] 'event_type' not mapped: using default value 'sale'.
  [info] 'discount_amount' not mapped: using default value '0'.
  [warning] transaction_id: 0.6% missing values.
  [info] 525,461 records and 4 mapped fields loaded.
analysis time: 2.2s

### level transaction: 4,681 records, 51 alerts
  categories: High risk=3, Policy violation=48, Statistical anomaly=0
  confidence: High=3, Medium=48, Low=0
  rules fired on alerts: {'SAL-01': 51}
   1. STRAWBERRY CERAMIC TRINKET BOX | High risk | High | 2009-12-01 07:45 | Main store | net 33,834.70 | qty 26,563 (max line 288)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
        [Indicator] 26563 items in one sale; a typical sale in this store has 296.
        [Indicator] Sale total 33,834.70 is 61.5x this store's typical sale (550.56).
   2. GARDEN PATH POCKET BOOK | High risk | High | 2009-12-04 08:40 | Main store | net 1,259.26 | qty 5,486 (max line 4,320)
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
        [Indicator] 4320 units of the same product in one sale.
   3.  WHITE CHERRY LIGHTS | High risk | High | 2009-12-01 07:45 | Main store | net 12,108.86 | qty 2,010 (max line 48)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
   4. SAVE THE PLANET MUG | Policy violation | Medium | 2009-12-01 07:45 | Main store | net 7,122.20 | qty 6,122 (max line 504)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
   5. PINK DOUGHNUT TRINKET POT  | Policy violation | Medium | 2009-12-01 07:45 | Main store | net 8,070.26 | qty 4,875 (max line 336)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
   6. DOOR MAT RED SPOT | Policy violation | Medium | 2010-02-03 07:31 | Main store | net 15,860.93 | qty 2,483 (max line 200)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
   7. 15CM CHRISTMAS GLASS BALL 20 LIGHTS | Policy violation | Medium | 2009-12-01 07:45 | Main store | net 10,492.14 | qty 1,339 (max line 48)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
   8. CERAMIC STRWBERRY DESIGN MUG | Policy violation | Medium | 2009-12-03 07:25 | Main store | net 3,369.26 | qty 2,331 (max line 480)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
   9. PINK CHERRY LIGHTS | Policy violation | Medium | 2009-12-01 07:45 | Main store | net 9,793.58 | qty 1,592 (max line 72)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
  10. RECORD FRAME 7" SINGLE SIZE  | Policy violation | Medium | 2009-12-01 07:45 | Main store | net 8,006.70 | qty 3,483 (max line 240)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.

derived file written: data\real\online_retail_ii_derived.csv

## Run B: both years, derived stand-ins (Event Type from 'C' invoices, Store=Country, Customer as 'employee')
rows: 1,067,371 | columns: ['Invoice', 'Event Type', 'StockCode', 'Description', 'Quantity', 'InvoiceDate', 'Price', 'Customer', 'Store']
auto-mapping:
  Event Type       -> event_type       High (1.0)
  Quantity         -> quantity         High (0.96)
  Store            -> location         High (0.84)
  Price            -> unit_price       High (0.76)
  InvoiceDate      -> date             Medium (0.65)
  Description      -> transaction_id   Medium (0.65)
  not used: Invoice, StockCode, Customer
  [info] 'discount_amount' not mapped: using default value '0'.
  [warning] transaction_id: 0.4% missing values.
  [info] 1,067,371 records and 6 mapped fields loaded.
analysis time: 3.9s

### level transaction: 5,682 records, 70 alerts
  categories: High risk=3, Policy violation=67, Statistical anomaly=0
  confidence: High=3, Medium=67, Low=0
  rules fired on alerts: {'SAL-01': 70}
   1. STRAWBERRY CERAMIC TRINKET BOX | High risk | High | 2009-12-01 07:45 | United Kingdom | net 48,626.76 | qty 37,612 (max line 504)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
        [Indicator] 37612 items in one sale; a typical sale in this store has 444.
        [Indicator] Sale total 48,626.76 is 56.3x this store's typical sale (864.10).
   2. SAVE THE PLANET MUG | High risk | High | 2009-12-01 07:45 | United Kingdom | net 13,955.91 | qty 11,698 (max line 824)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
   3. GARDEN PATH POCKET BOOK | High risk | High | 2009-12-04 08:40 | United Kingdom | net 1,317.91 | qty 5,555 (max line 4,320)
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
   4. DOUGHNUT LIP GLOSS  | Policy violation | Medium | 2011-03-24 08:44 | United Kingdom | net 13,720.77 | qty 10,415 (max line 400)
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
   5. RECORD FRAME 7" SINGLE SIZE  | Policy violation | Medium | 2009-12-01 07:45 | United Kingdom | net 19,371.46 | qty 7,861 (max line 240)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
   6. PINK DOUGHNUT TRINKET POT  | Policy violation | Medium | 2009-12-01 07:45 | United Kingdom | net 10,791.56 | qty 6,712 (max line 336)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
   7. SET OF TEA COFFEE SUGAR TINS PANTRY | Policy violation | Medium | 2011-06-08 08:12 | United Kingdom | net 23,514.17 | qty 4,805 (max line 1,412)
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
   8. 15CM CHRISTMAS GLASS BALL 20 LIGHTS | Policy violation | Medium | 2009-12-01 07:45 | United Kingdom | net 21,826.90 | qty 2,755 (max line 64)
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
   9. SET OF 6 SOLDIER SKITTLES | Policy violation | Medium | 2010-05-07 08:49 | United Kingdom | net 16,201.07 | qty 4,235 (max line 160)
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
  10. PANTRY WASHING UP BRUSH | Policy violation | Medium | 2011-03-02 08:26 | United Kingdom | net 6,401.97 | qty 4,097 (max line 666)
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.

(auto-mapping did not pick Customer as employee; mapped by hand: {'employee_id': 'Customer', 'location': 'Store', 'event_type': 'Event Type'})
analysis time: 4.7s

### level employee_day (customer-day stand-in): 2,178 records, 23 alerts
  categories: High risk=5, Policy violation=0, Statistical anomaly=18
  confidence: High=3, Medium=2, Low=18
   1. 17592 | 2009-12-01 | High risk | High | United Kingdom | txns 13 refunds 13
        [Policy violation SAL-04] 13 refunds within one hour (policy: max 4 without manager approval).
   2. 16321 | 2009-12-01 | High risk | High | Australia | txns 6 refunds 6
        [Policy violation SAL-04] 6 refunds within one hour (policy: max 4 without manager approval).
   3. 14695 | 2009-12-07 | High risk | High | United Kingdom | txns 7 refunds 4
        [Indicator] 4 refunds within one hour.
   4. 13091 | 2009-12-08 | High risk | Medium | United Kingdom | txns 2 refunds 2
        [Indicator] Refund rate 100% vs. 12% for colleagues on the same shift.
   5. 14337 | 2009-12-08 | High risk | Medium | United Kingdom | txns 2 refunds 2
        [Indicator] Refund rate 100% vs. 12% for colleagues on the same shift.
   6. 15750 | 2009-12-01 | Statistical anomaly | Low | United Kingdom | txns 9 refunds 3
        [Indicator] 3 refunds within one hour.
   7. 16779 | 2010-01-05 | Statistical anomaly | Low | United Kingdom | txns 2 refunds 2
        [Indicator] Refund rate 100% vs. 12% for colleagues on the same shift.
   8. 14895 | 2009-12-03 | Statistical anomaly | Low | United Kingdom | txns 1 refunds 1
        [Indicator] Refund rate 100% vs. 3% for colleagues on the same shift.
   9. 16570 | 2009-12-03 | Statistical anomaly | Low | United Kingdom | txns 1 refunds 1
        [Indicator] Refund rate 100% vs. 4% for colleagues on the same shift.
  10. 14507 | 2009-12-10 | Statistical anomaly | Low | United Kingdom | txns 1 refunds 1
        [Indicator] Refund rate 100% vs. 9% for colleagues on the same shift.

---
# Summary and judgement (written after Runs A-D)

Data: UCI Online Retail II (Chen, 2012), https://archive.ics.uci.edu/dataset/502/online+retail+ii, CC BY 4.0.
Real transactions of a UK online gift wholesaler, 1 Dec 2009 - 9 Dec 2011, 1,067,371 lines, 2 Excel sheets. No fraud labels.
Downloaded file: online_retail_ii.zip (45.6 MB) -> data/real/online_retail_ii/online_retail_II.xlsx.

## Findings about the app (not fixed, reported only)
1. The app's Excel reader (pd.read_excel) reads only the FIRST sheet: 525,461 of 1,067,371 rows (2009-2010 only).
2. Auto-mapping picked Description -> transaction_id (Medium) and left Invoice unused, although 'invoice' is an exact alias.
   Cause: Invoice is mostly numbers (489434), and the 'repeating_id' value check gives numeric IDs that repeat on many lines 0 points,
   so the text column Description (repeats too) wins. Result: Runs A/B grouped lines by PRODUCT, not by invoice -> meaningless "transactions".
   A user would see Medium confidence and could correct it in "Change the matching".
3. No event type column: every line, including cancellations ('C' invoices, negative qty), is treated as a sale.
4. No employee / store column: employee_day level does not run; location defaults to 'Main store'.
5. Rule SAL-01 (store open 9:00-20:59) fits a shop, not an online business that invoices from 7:00: in Run C it produced
   1,023 of 1,081 alerts. Treating the business as open 24h (Run D, in memory only) removes them.
6. Customers without an ID become one 'guest' account; in the customer-day stand-in, all top-10 alerts are 'guest' days
   (many different people summed together) -> false positives. Real use needs a real employee/cashier column.

## Plausibility (Run D: correct mapping, 45,336 invoices, 227 alerts, 10s)
- Rank 1-2 of 45,336: the two famous real data-entry errors of this dataset:
  80,995 x PAPER CRAFT, LITTLE BIRDIE (168,469.60, cancelled the same day as C581484) and
  74,215 x MEDIUM CERAMIC TOP STORAGE JAR (77,183.60, cancelled as C541433). Both High risk / High.
- Other top alerts: bulk orders of 7,000-19,000 units at a few pence each, 10,000 x tissues for exactly 10,000.00,
  repeated huge orders by one Danish customer (13902). Worth a look by a reviewer; most are probably genuine wholesale orders.
- Manual / fee lines (M, POST, AMAZONFEE, BANK CHARGES, ADJUST...): 4,419 invoices, only 4 alerted. The sales model does not
  look at StockCode or unit price, so odd manual prices are not a signal it uses.
- Largest cancellations (-168,469.60, -77,183.60, -38,970.00, -27,082.66 x2) are not in the transaction level (refunds are
  analysed per employee/day), so they appear only through the stand-in level.

Conclusion: with the correct mapping, the statistical detectors found the most extreme real cases first without any labels.
The rules and the employee level are designed for a physical shop with cashiers, so on this online-shop data they must be
configured (opening hours) or they give many false positives. Accuracy cannot be measured here because there are no labels.
