# RiskLens on UCI Online Retail II, corrected mapping
mapping used: {'transaction_id': 'Invoice', 'timestamp': 'InvoiceDate', 'employee_id': 'Customer', 'location': 'Store', 'event_type': 'Event Type', 'quantity': 'Quantity', 'unit_price': 'Price', 'sku': 'StockCode'}
  [info] 'discount_amount' not mapped: using default value '0'.
  [info] 1,067,371 records and 8 mapped fields loaded.
analysis time: 10.3s

## Run C: corrected mapping, project config unchanged (store hours 9-20)

### level transaction: 45,336 records, 1,081 alerts
  categories: High risk=58, Policy violation=1023, Statistical anomaly=0
  confidence: High=58, Medium=1023, Low=0
  rules fired on alerts: {'SAL-01': 1081}
   1. invoice 540689 | High risk | High | 2011-01-11 08:43 | United Kingdom | customer 17450 | net 12,797.52 | 4 lines | biggest line: 1,356 x HEART OF WICKER SMALL @ 1.93
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
        [Indicator] Sale total 12,797.52 is 51.5x this store's typical sale (248.48).
        [Indicator] 4510 items in one sale; a typical sale in this store has 120.
        [Indicator] 1356 units of the same product in one sale.
   2. invoice 531544 | High risk | High | 2010-11-09 07:56 | United Kingdom | customer 17381 | net 2,807.90 | 14 lines | biggest line: 1,200 x WORLD WAR 2 GLIDERS ASSTD DESIGNS @ 0.21
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
        [Indicator] 4020 items in one sale; a typical sale in this store has 120.
        [Indicator] 1200 units of the same product in one sale.
   3. invoice 573153 | High risk | High | 2011-10-28 07:39 | France | customer 12678 | net 8,895.76 | 61 lines | biggest line: 912 x RABBIT NIGHT LIGHT @ 1.79
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
        [Indicator] Sale total 8,895.76 is 22.7x this store's typical sale (392.14).
        [Indicator] 5205 items in one sale; a typical sale in this store has 214.
        [Indicator] 912 units of the same product in one sale.
   4. invoice 505745 | High risk | High | 2010-04-26 07:17 | United Kingdom | customer 16684 | net 2,816.62 | 11 lines | biggest line: 864 x PACK OF 12 PINK PAISLEY TISSUES  @ 0.25
        [Policy violation SAL-01] Sale recorded at 7:00 while the store is closed.
        [Indicator] 3202 items in one sale; a typical sale in this store has 120.
        [Indicator] 864 units of the same product in one sale.
   5. invoice 577810 | High risk | High | 2011-11-22 08:44 | United Kingdom | customer 17949 | net 720.00 | 1 lines | biggest line: 1,000 x POPCORN HOLDER @ 0.72
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
        [Indicator] 1000 units of the same product in one sale.
   6. invoice 563614 | High risk | High | 2011-08-18 08:51 | Australia | customer 12415 | net 21,880.44 | 97 lines | biggest line: 576 x MINI PAINT SET VINTAGE  @ 0.55
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
        [Indicator] Sale total 21,880.44 is 55.2x this store's typical sale (396.20).
        [Indicator] 12196 items in one sale; a typical sale in this store has 185.
   7. invoice 576374 | High risk | High | 2011-11-15 08:50 | United Kingdom | customer 13777 | net 6,260.90 | 19 lines | biggest line: 504 x STRAWBERRY CERAMIC TRINKET BOX @ 1.06
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
        [Indicator] Sale total 6,260.90 is 25.2x this store's typical sale (248.48).
        [Indicator] 3154 items in one sale; a typical sale in this store has 120.
   8. invoice 508095 | High risk | High | 2010-05-13 08:57 | United Kingdom | customer 12931 | net 4,798.80 | 11 lines | biggest line: 500 x PINK CREAM FELT CRAFT TRINKET BOX  @ 1.06
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
        [Indicator] 3560 items in one sale; a typical sale in this store has 120.
        [Indicator] Sale total 4,798.80 is 19.3x this store's typical sale (248.48).
   9. invoice 508096 | High risk | High | 2010-05-13 08:59 | United Kingdom | customer 12931 | net 4,815.80 | 11 lines | biggest line: 500 x 12 PENCILS SMALL TUBE RED SPOTTY @ 0.55
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
        [Indicator] 3564 items in one sale; a typical sale in this store has 120.
        [Indicator] Sale total 4,815.80 is 19.4x this store's typical sale (248.48).
  10. invoice 513647 | High risk | High | 2010-06-28 08:28 | Netherlands | customer 14646 | net 13,330.38 | 71 lines | biggest line: 320 x WHITE HANGING HEART T-LIGHT HOLDER @ 2.55
        [Policy violation SAL-01] Sale recorded at 8:00 while the store is closed.
        [Indicator] Sale total 13,330.38 is 22.1x this store's typical sale (602.38).
        [Indicator] 8954 items in one sale; a typical sale in this store has 340.

### level employee_day (customer-day stand-in): 39,058 records, 392 alerts
  categories: High risk=349, Policy violation=0, Statistical anomaly=43
  confidence: High=65, Medium=284, Low=43
   1. guest | 2011-10-24 | High risk | High | United Kingdom | txns 38 refunds 14
        [Policy violation SAL-04] 10 refunds within one hour (policy: max 4 without manager approval).
   2. guest | 2011-10-10 | High risk | High | United Kingdom | txns 26 refunds 6
        [Policy violation SAL-04] 5 refunds within one hour (policy: max 4 without manager approval).
   3. guest | 2010-04-29 | High risk | High | United Kingdom | txns 17 refunds 6
        [Policy violation SAL-04] 6 refunds within one hour (policy: max 4 without manager approval).
   4. guest | 2010-12-07 | High risk | High | United Kingdom | txns 32 refunds 10
        [Policy violation SAL-04] 5 refunds within one hour (policy: max 4 without manager approval).
   5. guest | 2011-05-16 | High risk | High | United Kingdom | txns 20 refunds 7
        [Policy violation SAL-04] 5 refunds within one hour (policy: max 4 without manager approval).
   6. guest | 2010-06-03 | High risk | High | United Kingdom | txns 16 refunds 6
        [Policy violation SAL-04] 5 refunds within one hour (policy: max 4 without manager approval).
   7. guest | 2010-10-19 | High risk | High | United Kingdom | txns 14 refunds 6
        [Policy violation SAL-04] 5 refunds within one hour (policy: max 4 without manager approval).
   8. guest | 2011-03-28 | High risk | High | United Kingdom | txns 22 refunds 6
        [Policy violation SAL-04] 6 refunds within one hour (policy: max 4 without manager approval).
   9. guest | 2011-02-21 | High risk | High | EIRE | txns 15 refunds 8
        [Policy violation SAL-04] 6 refunds within one hour (policy: max 4 without manager approval).
  10. guest | 2010-09-27 | High risk | High | United Kingdom | txns 13 refunds 7
        [Policy violation SAL-04] 7 refunds within one hour (policy: max 4 without manager approval).
  [info] 'discount_amount' not mapped: using default value '0'.
  [info] 1,067,371 records and 8 mapped fields loaded.
analysis time: 10.3s

## Run D: corrected mapping + shop treated as open 24h (in memory only)

### level transaction: 45,336 records, 227 alerts
  categories: High risk=190, Policy violation=0, Statistical anomaly=37
  confidence: High=43, Medium=153, Low=31
  rules fired on alerts: {}
   1. invoice 541431 | High risk | High | 2011-01-18 10:01 | United Kingdom | customer 12346 | net 77,183.60 | 1 lines | biggest line: 74,215 x MEDIUM CERAMIC TOP STORAGE JAR @ 1.04
        [Indicator] Sale total 77,183.60 is 310.6x this store's typical sale (248.48).
        [Indicator] 74215 units of the same product in one sale.
        [Indicator] 74215 items in one sale; a typical sale in this store has 120.
   2. invoice 581483 | High risk | High | 2011-12-09 09:15 | United Kingdom | customer 16446 | net 168,469.60 | 1 lines | biggest line: 80,995 x PAPER CRAFT , LITTLE BIRDIE @ 2.08
        [Indicator] Sale total 168,469.60 is 678.0x this store's typical sale (248.48).
        [Indicator] 80995 units of the same product in one sale.
        [Indicator] 80995 items in one sale; a typical sale in this store has 120.
   3. invoice 497946 | High risk | High | 2010-02-15 11:57 | Denmark | customer 13902 | net 16,973.10 | 30 lines | biggest line: 19,152 x BLACK AND WHITE PAISLEY FLOWER MUG @ 0.1
        [Indicator] 19152 units of the same product in one sale.
        [Indicator] 83774 items in one sale; a typical sale in this store has 398.
        [Indicator] Sale total 16,973.10 is 25.0x this store's typical sale (678.60).
   4. invoice 502269 | High risk | High | 2010-03-23 15:36 | United Kingdom | customer 17940 | net 10,000.00 | 4 lines | biggest line: 10,000 x PACK OF 12 PINK PAISLEY TISSUES  @ 0.25
        [Indicator] 40000 items in one sale; a typical sale in this store has 120.
        [Indicator] 10000 units of the same product in one sale.
        [Indicator] Sale total 10,000.00 is 40.2x this store's typical sale (248.48).
   5. invoice 530715 | High risk | High | 2010-11-04 11:36 | United Kingdom | customer 15838 | net 17,022.24 | 2 lines | biggest line: 9,360 x ROTATING SILVER ANGELS T-LIGHT HLDR @ 1.69
        [Indicator] 9360 units of the same product in one sale.
        [Indicator] 15696 items in one sale; a typical sale in this store has 120.
        [Indicator] Sale total 17,022.24 is 68.5x this store's typical sale (248.48).
   6. invoice 524174 | High risk | High | 2010-09-27 16:30 | United Kingdom | customer 13687 | net 11,880.84 | 45 lines | biggest line: 7,128 x SET/6 FRUIT SALAD PAPER CUPS @ 0.08
        [Indicator] 87167 items in one sale; a typical sale in this store has 120.
        [Indicator] 7128 units of the same product in one sale.
        [Indicator] Sale total 11,880.84 is 47.8x this store's typical sale (248.48).
   7. invoice 501534 | High risk | High | 2010-03-17 13:09 | Denmark | customer 13902 | net 6,866.30 | 10 lines | biggest line: 12,960 x SET/6 STRAWBERRY PAPER CUPS @ 0.1
        [Indicator] 12960 units of the same product in one sale.
        [Indicator] 63974 items in one sale; a typical sale in this store has 398.
   8. invoice 518505 | High risk | High | 2010-08-09 13:10 | France | customer 14277 | net 11,880.84 | 45 lines | biggest line: 7,128 x SET/6 FRUIT SALAD PAPER CUPS @ 0.08
        [Indicator] 87167 items in one sale; a typical sale in this store has 214.
        [Indicator] 7128 units of the same product in one sale.
        [Indicator] Sale total 11,880.84 is 30.3x this store's typical sale (392.14).
   9. invoice 521315 | High risk | High | 2010-09-03 12:01 | United Kingdom | customer 15838 | net 5,293.92 | 3 lines | biggest line: 7,128 x BROCADE RING PURSE  @ 0.19
        [Indicator] 7128 units of the same product in one sale.
        [Indicator] 13008 items in one sale; a typical sale in this store has 120.
        [Indicator] Sale total 5,293.92 is 21.3x this store's typical sale (248.48).
  10. invoice 495194 | High risk | High | 2010-01-21 15:11 | Denmark | customer 13902 | net 6,989.40 | 15 lines | biggest line: 9,312 x JAZZ HEARTS MEMO PAD @ 0.1
        [Indicator] 63302 items in one sale; a typical sale in this store has 398.
        [Indicator] 9312 units of the same product in one sale.

### level employee_day (customer-day stand-in): 39,058 records, 392 alerts
  categories: High risk=349, Policy violation=0, Statistical anomaly=43
  confidence: High=65, Medium=284, Low=43
   1. guest | 2011-10-24 | High risk | High | United Kingdom | txns 38 refunds 14
        [Policy violation SAL-04] 10 refunds within one hour (policy: max 4 without manager approval).
   2. guest | 2011-10-10 | High risk | High | United Kingdom | txns 26 refunds 6
        [Policy violation SAL-04] 5 refunds within one hour (policy: max 4 without manager approval).
   3. guest | 2010-04-29 | High risk | High | United Kingdom | txns 17 refunds 6
        [Policy violation SAL-04] 6 refunds within one hour (policy: max 4 without manager approval).
   4. guest | 2010-12-07 | High risk | High | United Kingdom | txns 32 refunds 10
        [Policy violation SAL-04] 5 refunds within one hour (policy: max 4 without manager approval).
   5. guest | 2011-05-16 | High risk | High | United Kingdom | txns 20 refunds 7
        [Policy violation SAL-04] 5 refunds within one hour (policy: max 4 without manager approval).
   6. guest | 2010-06-03 | High risk | High | United Kingdom | txns 16 refunds 6
        [Policy violation SAL-04] 5 refunds within one hour (policy: max 4 without manager approval).
   7. guest | 2010-10-19 | High risk | High | United Kingdom | txns 14 refunds 6
        [Policy violation SAL-04] 5 refunds within one hour (policy: max 4 without manager approval).
   8. guest | 2011-03-28 | High risk | High | United Kingdom | txns 22 refunds 6
        [Policy violation SAL-04] 6 refunds within one hour (policy: max 4 without manager approval).
   9. guest | 2011-02-21 | High risk | High | EIRE | txns 15 refunds 8
        [Policy violation SAL-04] 6 refunds within one hour (policy: max 4 without manager approval).
  10. guest | 2010-09-27 | High risk | High | United Kingdom | txns 13 refunds 7
        [Policy violation SAL-04] 7 refunds within one hour (policy: max 4 without manager approval).

## Known cases in the data: did Run D flag them?
  80,995 x PAPER CRAFT, LITTLE BIRDIE (2011-12-09): invoice 581483, alert=True, High risk, rank 1 of 45,336
  74,215 x MEDIUM CERAMIC TOP STORAGE JAR (2011-01-18): invoice 541431, alert=True, High risk, rank 1 of 45,336
  invoices containing manual/fee StockCodes (M, POST, AMAZONFEE, BANK CHARGES, ADJUST...): 4,419 in sales level, 4 alerted
  5 largest cancellations (value): {'C581484': -168469.6, 'C541433': -77183.6, 'C556445': -38970.0, 'C537630': -27082.66, 'C537651': -27082.66}
  cancellations are refunds: they are not in the transaction level (sales only); they feed the customer-day level.