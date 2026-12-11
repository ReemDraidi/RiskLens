# UCI Online Retail II via the plain upload path (after fixes)
read time: 31s | sheets: {'Year 2009-2010': 525461, 'Year 2010-2011': 541910}
sheet message shown in the app: Found 2 sheets with the same columns (Year 2009-2010, Year 2010-2011): they were combined into one table of 1,067,371 rows.
rows analysed: 1,067,371
auto-mapping (no manual changes):
  Quantity       -> quantity         High (0.96)
  Price          -> unit_price       High (0.76)
  Invoice        -> transaction_id   High (0.75)
  InvoiceDate    -> date             Medium (0.65)
  not used: StockCode, Description, Customer ID, Country

## Run: default config (6.4s)
  [warning] No 'event_type' column: 22,950 rows with a negative quantity or net_amount are treated as 'refund'.
### transaction: 41,944 records, 1,080 alerts | High risk=47, Policy violation=1033, Statistical anomaly=0 | rules: {'SAL-01': 1080}
  80,995 x PAPER CRAFT, LITTLE BIRDIE: invoice 581483, alert=False, Normal, rank 1081 of 41,944
  74,215 x MEDIUM CERAMIC TOP STORAGE JAR: invoice 541431, alert=False, Normal, rank 1081 of 41,944
  top 1: invoice 540689 | High risk | High | net 12,797.52 | qty 4,510
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
        [Indicator] Sale total 12,797.52 is 43.3x this store's typical sale (295.69).
        [Indicator] 4510 items in one sale; a typical sale in this store has 143.
        [Indicator] 1356 units of the same product in one sale.
  top 2: invoice 531544 | High risk | High | net 2,807.90 | qty 4,020
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
        [Indicator] 4020 items in one sale; a typical sale in this store has 143.
        [Indicator] 1200 units of the same product in one sale.
  top 3: invoice 573153 | High risk | High | net 8,895.76 | qty 5,205
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
        [Indicator] Sale total 8,895.76 is 30.1x this store's typical sale (295.69).
        [Indicator] 5205 items in one sale; a typical sale in this store has 143.
        [Indicator] 912 units of the same product in one sale.
  top 4: invoice 505745 | High risk | High | net 2,816.62 | qty 3,202
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
        [Indicator] 3202 items in one sale; a typical sale in this store has 143.
        [Indicator] 864 units of the same product in one sale.
  top 5: invoice 577810 | High risk | High | net 720.00 | qty 1,000
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
        [Indicator] 1000 units of the same product in one sale.

## Run: 'Online shop / open 24 hours' ticked (5.9s)
  [warning] No 'event_type' column: 22,950 rows with a negative quantity or net_amount are treated as 'refund'.
### transaction: 41,944 records, 210 alerts | High risk=204, Policy violation=0, Statistical anomaly=6 | rules: {}
  80,995 x PAPER CRAFT, LITTLE BIRDIE: invoice 581483, alert=True, High risk, rank 1 of 41,944
  74,215 x MEDIUM CERAMIC TOP STORAGE JAR: invoice 541431, alert=True, High risk, rank 1 of 41,944
  top 1: invoice 497946 | High risk | High | net 16,973.10 | qty 83,774
        [Indicator] 19152 units of the same product in one sale.
        [Indicator] 83774 items in one sale; a typical sale in this store has 143.
        [Indicator] Sale total 16,973.10 is 57.4x this store's typical sale (295.69).
  top 2: invoice 541431 | High risk | High | net 77,183.60 | qty 74,215
        [Indicator] Sale total 77,183.60 is 261.0x this store's typical sale (295.69).
        [Indicator] 74215 units of the same product in one sale.
        [Indicator] 74215 items in one sale; a typical sale in this store has 143.
  top 3: invoice 581483 | High risk | High | net 168,469.60 | qty 80,995
        [Indicator] Sale total 168,469.60 is 569.8x this store's typical sale (295.69).
        [Indicator] 80995 units of the same product in one sale.
        [Indicator] 80995 items in one sale; a typical sale in this store has 143.
  top 4: invoice 501534 | High risk | High | net 6,866.30 | qty 63,974
        [Indicator] 12960 units of the same product in one sale.
        [Indicator] 63974 items in one sale; a typical sale in this store has 143.
        [Indicator] Sale total 6,866.30 is 23.2x this store's typical sale (295.69).
  top 5: invoice 502269 | High risk | High | net 10,000.00 | qty 40,000
        [Indicator] 10000 units of the same product in one sale.
        [Indicator] 40000 items in one sale; a typical sale in this store has 143.
        [Indicator] Sale total 10,000.00 is 33.8x this store's typical sale (295.69).