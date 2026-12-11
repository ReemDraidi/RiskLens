# RiskLens CSV tests

## Sample file — sales (300 rows, no labels)
file: sample_sales.csv  | domain: sales
rows: 300 | columns: 27
auto-mapping:
  Timestamp                    -> timestamp          High (1.0)
  Event Type                   -> event_type         High (1.0)
  Payment Method               -> payment_method     High (1.0)
  Transaction ID               -> transaction_id     High (0.96)
  Qty                          -> quantity           High (0.96)
  Discounts                    -> discount_amount    High (0.96)
  Shift                        -> shift              High (0.84)
  Location                     -> location           High (0.84)
  Employee ID                  -> employee_id        High (0.8)
  SKU                          -> sku                High (0.8)
  Unit Price                   -> unit_price         High (0.76)
  Gross Sales                  -> gross_amount       High (0.76)
  Net Sales                    -> net_amount         High (0.76)
  anomaly_id                   -> label_type         Low (0.46)
  not used: Date, Time, Time Zone, Category, Item, Price Point Name, Tax, Total Collected, Device Name, Customer ID, Unit Cost, Gross Profit, Hour
analysis time: 0.6s

### level: transaction — 171 records, 2 alerts
  categories: High risk=0, Policy violation=0, Statistical anomaly=2
  confidence: High=0, Medium=2, Low=0
  top 1: transaction_id=TXN1000013 | Statistical anomaly | Medium | score=0.994
      [Indicator] Several indicators are moderately high at the same time, an unusual combination for this kind of record.
  top 2: transaction_id=TXN1000246 | Statistical anomaly | Medium | score=0.994
      [Indicator] Several indicators are moderately high at the same time, an unusual combination for this kind of record.

### level: employee_day — 60 records, 1 alerts
  categories: High risk=1, Policy violation=0, Statistical anomaly=0
  confidence: High=1, Medium=0, Low=0
  top 1: employee_id=EMP023 | High risk | High | score=1.000
      [Indicator] Several indicators are moderately high at the same time, an unusual combination for this kind of record.

## Labelled file — sales (37,493 rows, with known anomalies)
file: labelled_sales.csv  | domain: sales
rows: 37,493 | columns: 29
auto-mapping:
  Timestamp                    -> timestamp          High (1.0)
  Event Type                   -> event_type         High (1.0)
  Payment Method               -> payment_method     High (1.0)
  is_injected_anomaly          -> label              High (1.0)
  Transaction ID               -> transaction_id     High (0.96)
  Qty                          -> quantity           High (0.96)
  Discounts                    -> discount_amount    High (0.96)
  Shift                        -> shift              High (0.84)
  Location                     -> location           High (0.84)
  Employee ID                  -> employee_id        High (0.8)
  SKU                          -> sku                High (0.8)
  Unit Price                   -> unit_price         High (0.76)
  Gross Sales                  -> gross_amount       High (0.76)
  Net Sales                    -> net_amount         High (0.76)
  anomaly_type                 -> label_type         High (0.75)
  not used: Date, Time, Time Zone, Category, Item, Price Point Name, Tax, Total Collected, Device Name, Customer ID, Unit Cost, Gross Profit, Hour, anomaly_id
analysis time: 7.1s

### level: transaction — 22,091 records, 110 alerts
  categories: High risk=85, Policy violation=0, Statistical anomaly=25
  confidence: High=84, Medium=21, Low=5
  evaluation (test period): true anomalies=25, alerts=55, recall=100.0%, precision=45.5%, P@k=96.0%, PR-AUC=0.982
  top 1: transaction_id=TXN1074128 | High risk | High | score=5.999
      [Policy violation SAL-02] Discount of 77% exceeds the 50% maximum allowed without manager approval.
      [Risk indicator SAL-03] Discount is 72% points above what other sales received that day.
  top 2: transaction_id=TXN1087725 | High risk | High | score=5.998
      [Policy violation SAL-02] Discount of 90% exceeds the 50% maximum allowed without manager approval.
      [Risk indicator SAL-03] Discount is 85% points above what other sales received that day.
  top 3: transaction_id=TXN1101097 | High risk | High | score=5.998
      [Policy violation SAL-02] Discount of 85% exceeds the 50% maximum allowed without manager approval.
      [Risk indicator SAL-03] Discount is 80% points above what other sales received that day.

### level: employee_day — 3,446 records, 34 alerts
  categories: High risk=19, Policy violation=0, Statistical anomaly=15
  confidence: High=7, Medium=13, Low=14
  evaluation (test period): true anomalies=5, alerts=17, recall=100.0%, precision=29.4%, P@k=40.0%, PR-AUC=0.605
  top 1: employee_id=EMP018 | High risk | High | score=3.996
      [Policy violation SAL-04] 6 refunds within one hour (policy: max 4 without manager approval).
      [Indicator] 6 refunds paid out in cash (total 295.00).
      [Indicator] Refund rate 55% vs. 18% for colleagues on the same shift.
  top 2: employee_id=EMP003 | High risk | High | score=1.000
      [Indicator] Discounts of 35% over the last 7 working days; usual level 5%.
      [Indicator] Discounts of 35% vs. 6% for colleagues in the same store.
  top 3: employee_id=EMP003 | High risk | High | score=0.999
      [Indicator] Discounts of 33% vs. 6% for colleagues in the same store.
      [Indicator] Discounts of 33% over the last 7 working days; usual level 5%.

## Sample file — procurement (300 rows, no labels)
file: sample_procurement.csv  | domain: procurement
rows: 300 | columns: 19
auto-mapping:
  order_date                   -> order_date         High (1.0)
  approved_by                  -> approved_by        High (1.0)
  invoice_date                 -> invoice_date       High (1.0)
  qty_ordered                  -> qty_ordered        High (0.96)
  qty_received                 -> qty_received       High (0.96)
  invoice_qty                  -> invoice_qty        High (0.96)
  location                     -> location           High (0.84)
  category                     -> category           High (0.84)
  supplier_id                  -> supplier_id        High (0.8)
  sku                          -> sku                High (0.8)
  requested_by                 -> requested_by       High (0.8)
  unit_price                   -> unit_price         High (0.76)
  line_total                   -> line_total         High (0.76)
  invoice_amount               -> invoice_amount     High (0.76)
  po_id                        -> po_id              High (0.75)
  invoice_id                   -> invoice_id         High (0.75)
  not used: supplier_name, item, receipt_date
analysis time: 0.9s

### level: purchase_line — 300 records, 2 alerts
  categories: High risk=2, Policy violation=0, Statistical anomaly=0
  confidence: High=2, Medium=0, Low=0
  top 1: po_id=PO000002 | High risk | High | score=1.000
      [Indicator] Ordered 5 units of SQ-1008; this site usually orders 3.
  top 2: po_id=PO000002 | High risk | High | score=0.997
      [Indicator] Ordered 7 units of SQ-1006; this site usually orders 4.

### level: purchase_order — 32 records, 1 alerts
  categories: High risk=1, Policy violation=0, Statistical anomaly=0
  confidence: High=1, Medium=0, Low=0
  top 1: po_id=PO002522 | High risk | High | score=1.000
      [Indicator] Several indicators are moderately high at the same time, an unusual combination for this kind of record.

### level: supplier_month — 30 records, 30 alerts
  categories: High risk=30, Policy violation=0, Statistical anomaly=0
  confidence: High=30, Medium=0, Low=0
  top 1: employee_id=EMP001 | High risk | High | score=1.000
      [Indicator] Several indicators are moderately high at the same time, an unusual combination for this kind of record.
  top 2: employee_id=EMP001 | High risk | High | score=1.000
      [Indicator] Several indicators are moderately high at the same time, an unusual combination for this kind of record.
  top 3: employee_id=EMP001 | High risk | High | score=1.000
      [Indicator] Several indicators are moderately high at the same time, an unusual combination for this kind of record.

## Labelled file — procurement (33,097 rows, with known anomalies)
file: labelled_procurement.csv  | domain: procurement
rows: 33,097 | columns: 21
auto-mapping:
  order_date                   -> order_date         High (1.0)
  approved_by                  -> approved_by        High (1.0)
  invoice_date                 -> invoice_date       High (1.0)
  is_injected_anomaly          -> label              High (1.0)
  po_id                        -> po_id              High (0.96)
  qty_ordered                  -> qty_ordered        High (0.96)
  qty_received                 -> qty_received       High (0.96)
  invoice_id                   -> invoice_id         High (0.96)
  invoice_qty                  -> invoice_qty        High (0.96)
  location                     -> location           High (0.84)
  category                     -> category           High (0.84)
  supplier_id                  -> supplier_id        High (0.8)
  sku                          -> sku                High (0.8)
  requested_by                 -> requested_by       High (0.8)
  unit_price                   -> unit_price         High (0.76)
  line_total                   -> line_total         High (0.76)
  invoice_amount               -> invoice_amount     High (0.76)
  anomaly_type                 -> label_type         High (0.75)
  not used: supplier_name, item, receipt_date
analysis time: 10.0s

### level: purchase_line — 33,097 records, 167 alerts
  categories: High risk=125, Policy violation=0, Statistical anomaly=42
  confidence: High=128, Medium=39, Low=0
  evaluation (test period): true anomalies=57, alerts=81, recall=100.0%, precision=70.4%, P@k=100.0%, PR-AUC=1.000
  top 1: po_id=PO001228 | High risk | High | score=3.987
      [Policy violation PRC-04] Invoice is for 11 units but only 4 were received.
  top 2: po_id=PO002276 | High risk | High | score=3.978
      [Policy violation PRC-04] Invoice is for 9 units but only 3 were received.
  top 3: po_id=PO003140 | High risk | High | score=3.929
      [Policy violation PRC-04] Invoice is for 17 units but only 8 were received.

### level: purchase_order — 3,179 records, 50 alerts
  categories: High risk=24, Policy violation=18, Statistical anomaly=8
  confidence: High=24, Medium=26, Low=0
  evaluation (test period): true anomalies=19, alerts=17, recall=89.5%, precision=100.0%, P@k=100.0%, PR-AUC=1.000
  top 1: po_id=PO001412 | High risk | High | score=4.000
      [Policy violation PRC-01] Order total 15,223.12 is above the approval limit (2,500) but was not approved.
      [Indicator] Order total 15,223.12 is unusually high.
      [Indicator] Orders to this supplier within 2 days total 15,223.12, 6.1x the approval limit.
  top 2: po_id=PO002447 | High risk | High | score=4.000
      [Policy violation PRC-01] Order total 15,591.17 is above the approval limit (2,500) but was not approved.
      [Indicator] Order total 15,591.17 is unusually high.
      [Indicator] Orders to this supplier within 2 days total 15,591.17, 6.2x the approval limit.
  top 3: po_id=PO002453 | High risk | High | score=4.000
      [Policy violation PRC-01] Order total 16,396.95 is above the approval limit (2,500) but was not approved.
      [Indicator] Order total 16,396.95 is unusually high.
      [Indicator] Orders to this supplier within 2 days total 16,396.95, 6.6x the approval limit.

### level: supplier_month — 750 records, 15 alerts
  categories: High risk=4, Policy violation=0, Statistical anomaly=11
  confidence: High=4, Medium=0, Low=11
  evaluation (test period): true anomalies=4, alerts=6, recall=100.0%, precision=66.7%, P@k=100.0%, PR-AUC=1.000
  top 1: employee_id=EMP009 | High risk | High | score=2.999
      [Risk indicator PRC-06] Apparel spending is 6.4x the usual month.
  top 2: employee_id=EMP015 | High risk | High | score=2.996
      [Risk indicator PRC-06] Footwear spending is 6.4x the usual month.
  top 3: employee_id=EMP005 | High risk | High | score=2.995
      [Risk indicator PRC-06] Accessories spending is 5.7x the usual month.

## Sample file — inventory (300 rows, no labels)
file: sample_inventory.csv  | domain: inventory
rows: 300 | columns: 12
auto-mapping:
  count_date                   -> count_date         High (1.0)
  opening_qty                  -> opening_qty        High (1.0)
  received_qty                 -> received_qty       High (1.0)
  sold_qty                     -> sold_qty           High (1.0)
  expected_qty                 -> expected_qty       High (1.0)
  counted_qty                  -> counted_qty        High (1.0)
  location                     -> location           High (0.84)
  category                     -> category           High (0.84)
  sku                          -> sku                High (0.8)
  counted_by                   -> counted_by         High (0.8)
  unit_cost                    -> unit_cost          High (0.76)
  not used: item
analysis time: 0.5s

### level: stock_count — 300 records, 1 alerts
  categories: High risk=1, Policy violation=0, Statistical anomaly=0
  confidence: High=1, Medium=0, Low=0
  top 1: sku=SQ-1032 | High risk | High | score=1.000
      [Indicator] Missing stock is worth 67.08.
      [Indicator] 1 of 6 expected units are missing (17%); usual loss for this item is 16.7%.

### level: clerk_week — 5 records, 1 alerts
  categories: High risk=1, Policy violation=0, Statistical anomaly=0
  confidence: High=1, Medium=0, Low=0
  top 1: employee_id=EMP011 | High risk | High | score=1.000
      [Indicator] Several indicators are moderately high at the same time, an unusual combination for this kind of record.

## Labelled file — inventory (35,175 rows, with known anomalies)
file: labelled_inventory.csv  | domain: inventory
rows: 35,175 | columns: 14
auto-mapping:
  count_date                   -> count_date         High (1.0)
  opening_qty                  -> opening_qty        High (1.0)
  received_qty                 -> received_qty       High (1.0)
  sold_qty                     -> sold_qty           High (1.0)
  expected_qty                 -> expected_qty       High (1.0)
  counted_qty                  -> counted_qty        High (1.0)
  is_injected_anomaly          -> label              High (1.0)
  location                     -> location           High (0.84)
  category                     -> category           High (0.84)
  sku                          -> sku                High (0.8)
  counted_by                   -> counted_by         High (0.8)
  unit_cost                    -> unit_cost          High (0.76)
  anomaly_type                 -> label_type         High (0.75)
  not used: item
analysis time: 6.3s

### level: stock_count — 35,175 records, 106 alerts
  categories: High risk=105, Policy violation=0, Statistical anomaly=1
  confidence: High=82, Medium=24, Low=0
  evaluation (test period): true anomalies=36, alerts=52, recall=100.0%, precision=69.2%, P@k=97.2%, PR-AUC=0.986
  top 1: sku=SQ-1047 | High risk | High | score=4.000
      [Risk indicator INV-01] 17 units (47%) missing with no recorded reason.
      [Indicator] Missing stock is worth 214.20.
  top 2: sku=SQ-1014 | High risk | High | score=4.000
      [Risk indicator INV-01] 22 units (47%) missing with no recorded reason.
      [Indicator] Missing stock is worth 396.00.
  top 3: sku=SQ-1006 | High risk | High | score=4.000
      [Risk indicator INV-01] 27 units (49%) missing with no recorded reason.
      [Indicator] Missing stock is worth 184.14.

### level: clerk_week — 525 records, 26 alerts
  categories: High risk=1, Policy violation=0, Statistical anomaly=25
  confidence: High=0, Medium=3, Low=23
  evaluation (test period): true anomalies=6, alerts=11, recall=100.0%, precision=54.5%, P@k=83.3%, PR-AUC=0.931
  top 1: employee_id=EMP008 | High risk | Medium | score=0.996
      [Indicator] Over the last 4 counts by this person, 8.9% of stock value went missing; usual for this store is 0.7%.
  top 2: employee_id=EMP008 | Statistical anomaly | Medium | score=0.992
      [Indicator] Over the last 4 counts by this person, 9.1% of stock value went missing; usual for this store is 0.7%.
  top 3: employee_id=EMP003 | Statistical anomaly | Medium | score=0.974
      [Indicator] 32 units (870.07) missing in this count.

## Sample file — bank (300 rows, no labels)
file: sample_bank.csv  | domain: bank
rows: 300 | columns: 10
auto-mapping:
  step                         -> step               High (1.0)
  type                         -> tx_type            High (1.0)
  nameOrig                     -> account_id         High (1.0)
  oldbalanceOrg                -> balance_before     High (1.0)
  newbalanceOrig               -> balance_after      High (1.0)
  nameDest                     -> receiver_id        High (1.0)
  oldbalanceDest               -> receiver_balance_before High (1.0)
  newbalanceDest               -> receiver_balance_after High (1.0)
  isFlaggedFraud               -> system_flag        High (1.0)
  amount                       -> amount             High (0.76)
  not used: none
analysis time: 0.3s

### level: payment — 300 records, 2 alerts
  categories: High risk=2, Policy violation=0, Statistical anomaly=0
  confidence: High=2, Medium=0, Low=0
  top 1: employee_id=C137533655 | High risk | High | score=4.000
      [Risk indicator BNK-01] The whole balance (20,128.00) left the account in one transfer: a typical sign of a taken-over account.
  top 2: employee_id=C1364127192 | High risk | High | score=4.000
      [Risk indicator BNK-01] The whole balance (35,063.63) left the account in one transfer: a typical sign of a taken-over account.

## Labelled file — bank (100,000 rows, with known anomalies)
file: labelled_bank.csv  | domain: bank
rows: 100,000 | columns: 11
auto-mapping:
  step                         -> step               High (1.0)
  type                         -> tx_type            High (1.0)
  nameOrig                     -> account_id         High (1.0)
  oldbalanceOrg                -> balance_before     High (1.0)
  newbalanceOrig               -> balance_after      High (1.0)
  nameDest                     -> receiver_id        High (1.0)
  oldbalanceDest               -> receiver_balance_before High (1.0)
  newbalanceDest               -> receiver_balance_after High (1.0)
  isFlaggedFraud               -> system_flag        High (1.0)
  isFraud                      -> label              High (1.0)
  amount                       -> amount             High (0.76)
  not used: none
analysis time: 5.9s

### level: payment — 100,000 records, 300 alerts
  categories: High risk=22, Policy violation=0, Statistical anomaly=278
  confidence: High=32, Medium=89, Low=179
  evaluation (test period): true anomalies=23, alerts=141, recall=91.3%, precision=14.9%, P@k=60.9%, PR-AUC=0.766
  top 1: employee_id=C2050703310 | High risk | High | score=3.999
      [Risk indicator BNK-01] The whole balance (10,000,000.00) left the account in one cash_out: a typical sign of a taken-over account.
      [Indicator] cash_out of 10,000,000.00; the usual cash_out is about 154,310.41.
  top 2: employee_id=C841995363 | High risk | High | score=3.999
      [Risk indicator BNK-01] The whole balance (3,477,438.49) left the account in one cash_out: a typical sign of a taken-over account.
      [Indicator] cash_out of 3,477,438.49; the usual cash_out is about 154,310.41.
  top 3: employee_id=C901331326 | High risk | High | score=3.999
      [Risk indicator BNK-01] The whole balance (2,686,564.04) left the account in one cash_out: a typical sign of a taken-over account.
      [Indicator] cash_out of 2,686,564.04; the usual cash_out is about 154,310.41.

## Messy Arabic sales export (Jan–Apr 2024, with is_fraud labels)
file: messy_sales_arabic.csv  | domain: sales
rows: 23,478 | columns: 12
auto-mapping:
  نوع العملية                  -> event_type         High (1.0)
  طريقة الدفع                  -> payment_method     High (1.0)
  is_fraud                     -> label              High (1.0)
  خصم                          -> discount_amount    High (0.96)
  التاريخ                      -> date               High (0.91)
  الوقت                        -> time               High (0.91)
  رقم الفاتورة                 -> transaction_id     High (0.87)
  الكمية                       -> quantity           High (0.87)
  الفرع                        -> location           Medium (0.75)
  الكاشير                      -> employee_id        Medium (0.71)
  المبلغ                       -> net_amount         Medium (0.67)
  not used: ملاحظات
analysis time: 1.7s

### level: transaction — 13,805 records, 69 alerts
  categories: High risk=48, Policy violation=0, Statistical anomaly=21
  confidence: High=48, Medium=21, Low=0
  top 1: transaction_id=TXN1074128 | High risk | High | score=5.999
      [Policy violation SAL-02] Discount of 77% exceeds the 50% maximum allowed without manager approval.
      [Risk indicator SAL-03] Discount is 72% points above what other sales received that day.
  top 2: transaction_id=TXN1065633 | High risk | High | score=5.998
      [Policy violation SAL-02] Discount of 80% exceeds the 50% maximum allowed without manager approval.
      [Risk indicator SAL-03] Discount is 75% points above what other sales received that day.
  top 3: transaction_id=TXN1006461 | High risk | High | score=5.992
      [Policy violation SAL-02] Discount of 84% exceeds the 50% maximum allowed without manager approval.
      [Risk indicator SAL-03] Discount is 79% points above what other sales received that day.

### level: employee_day — 2,281 records, 32 alerts
  categories: High risk=16, Policy violation=0, Statistical anomaly=16
  confidence: High=17, Medium=4, Low=11
  top 1: employee_id=EMP012 | Statistical anomaly | High | score=2.993
      [Risk indicator SAL-05] 11% of transactions voided over the last 7 working days.
      [Indicator] Discounts of 10% vs. 3% for colleagues in the same store.
  top 2: employee_id=EMP013 | High risk | High | score=0.999
      [Indicator] Discounts of 25% over the last 7 working days; usual level 6%.
      [Indicator] Discounts of 25% vs. 4% for colleagues in the same store.
  top 3: employee_id=EMP013 | High risk | High | score=0.999
      [Indicator] Discounts of 27% over the last 7 working days; usual level 6%.
      [Indicator] Discounts of 27% vs. 5% for colleagues in the same store.