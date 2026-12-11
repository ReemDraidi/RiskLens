
## S00 clean English, ISO dates, UTF-8
file: variants/S00.csv
loaded: yes, 23,478 rows x 12 cols
mapping: Date -> date (High) | Time -> time (High) | Event Type -> event_type (High) | Payment Method -> payment_method (High) | is_fraud -> label (High) | Transaction ID -> transaction_id (High) | Qty -> quantity (High) | Discounts -> discount_amount (High) | Location -> location (High) | Employee ID -> employee_id (High) | SKU -> sku (High) | Net Sales -> net_amount (High)
not used: none
values that failed to parse: none
analysis: ok (1.9s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 32 alerts {'High risk': 16, 'Statistical anomaly': 16}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10

## S01 UTF-8 with BOM
file: variants/S01.csv
loaded: yes, 23,478 rows x 12 cols
mapping: Date -> date (High) | Time -> time (High) | Event Type -> event_type (High) | Payment Method -> payment_method (High) | is_fraud -> label (High) | Transaction ID -> transaction_id (High) | Qty -> quantity (High) | Discounts -> discount_amount (High) | Location -> location (High) | Employee ID -> employee_id (High) | SKU -> sku (High) | Net Sales -> net_amount (High)
not used: none
values that failed to parse: none
analysis: ok (1.7s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 32 alerts {'High risk': 16, 'Statistical anomaly': 16}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10

## S02 Arabic headers + Arabic text values
file: variants/S02.csv
loaded: yes, 23,478 rows x 12 cols
mapping: نوع العملية -> event_type (High) | طريقة الدفع -> payment_method (High) | is_fraud -> label (High) | التاريخ -> date (High) | الوقت -> time (High) | رقم الفاتورة -> transaction_id (High) | الكمية -> quantity (High) | الخصم -> discount_amount (High) | رمز الصنف -> sku (High) | الفرع -> location (Medium) | المبلغ -> net_amount (Medium) | الموظف -> employee_id (Low)
not used: none
values that failed to parse: none
analysis: ok (1.6s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 31 alerts {'Statistical anomaly': 16, 'High risk': 15}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10

## S03 Arabic + 'JOD 1,250.50' / 'JOD (35.00)'
file: variants/S03.csv
loaded: yes, 23,478 rows x 12 cols
mapping: نوع العملية -> event_type (High) | طريقة الدفع -> payment_method (High) | is_fraud -> label (High) | التاريخ -> date (High) | الوقت -> time (High) | رقم الفاتورة -> transaction_id (High) | الكمية -> quantity (High) | الخصم -> discount_amount (High) | رمز الصنف -> sku (High) | الفرع -> location (Medium) | المبلغ -> net_amount (Medium) | الموظف -> employee_id (Low)
not used: none
values that failed to parse: none
analysis: ok (1.7s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 31 alerts {'Statistical anomaly': 16, 'High risk': 15}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10

## S04 Arabic + suffix '35.00 د.أ', negatives '-35'
file: variants/S04.csv
loaded: yes, 23,478 rows x 12 cols
mapping: نوع العملية -> event_type (High) | طريقة الدفع -> payment_method (High) | is_fraud -> label (High) | التاريخ -> date (High) | الوقت -> time (High) | رقم الفاتورة -> transaction_id (High) | الكمية -> quantity (High) | الخصم -> discount_amount (High) | رمز الصنف -> sku (High) | الفرع -> location (Medium) | المبلغ -> net_amount (Medium) | الموظف -> employee_id (Low)
not used: none
values that failed to parse: none
analysis: ok (1.8s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 31 alerts {'Statistical anomaly': 16, 'High risk': 15}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10

## S05 Arabic-Indic digits in amounts, qty, dates, times
file: variants/S05.csv
loaded: yes, 23,478 rows x 12 cols
mapping: نوع العملية -> event_type (High) | طريقة الدفع -> payment_method (High) | is_fraud -> label (High) | التاريخ -> date (High) | الوقت -> time (High) | رقم الفاتورة -> transaction_id (High) | الكمية -> quantity (High) | الخصم -> discount_amount (High) | رمز الصنف -> sku (High) | الفرع -> location (Medium) | المبلغ -> net_amount (Medium) | الموظف -> employee_id (Low)
not used: none
values that failed to parse: none
analysis: ok (1.7s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 31 alerts {'Statistical anomaly': 16, 'High risk': 15}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10

## S06 Arabic-Indic digits, but times in Latin digits
file: variants/S06.csv
loaded: yes, 23,478 rows x 12 cols
mapping: نوع العملية -> event_type (High) | طريقة الدفع -> payment_method (High) | is_fraud -> label (High) | التاريخ -> date (High) | الوقت -> time (High) | رقم الفاتورة -> transaction_id (High) | الكمية -> quantity (High) | الخصم -> discount_amount (High) | رمز الصنف -> sku (High) | الفرع -> location (Medium) | المبلغ -> net_amount (Medium) | الموظف -> employee_id (Low)
not used: none
values that failed to parse: none
analysis: ok (1.8s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 31 alerts {'Statistical anomaly': 16, 'High risk': 15}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10

## S07 European '1.250,50', semicolon ';'
file: variants/S07.csv
loaded: yes, 23,478 rows x 12 cols
mapping: Date -> date (High) | Time -> time (High) | Event Type -> event_type (High) | Payment Method -> payment_method (High) | is_fraud -> label (High) | Transaction ID -> transaction_id (High) | Qty -> quantity (High) | Discounts -> discount_amount (High) | Location -> location (High) | Employee ID -> employee_id (High) | SKU -> sku (High) | Net Sales -> net_amount (High)
not used: none
values that failed to parse: none
analysis: ok (1.7s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 32 alerts {'High risk': 16, 'Statistical anomaly': 16}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10

## S08 European, whole numbers as '1.250' (no ,00)
file: variants/S08.csv
loaded: yes, 23,478 rows x 12 cols
mapping: Date -> date (High) | Time -> time (High) | Event Type -> event_type (High) | Payment Method -> payment_method (High) | is_fraud -> label (High) | Transaction ID -> transaction_id (High) | Qty -> quantity (High) | Discounts -> discount_amount (High) | Location -> location (High) | Employee ID -> employee_id (High) | SKU -> sku (High) | Net Sales -> net_amount (High)
not used: none
values that failed to parse: none
analysis: ok (1.6s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 32 alerts {'High risk': 16, 'Statistical anomaly': 16}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10

## S09 amounts with spaces '1 250.50', tab-delimited
file: variants/S09.csv
loaded: yes, 23,478 rows x 12 cols
mapping: Date -> date (High) | Time -> time (High) | Event Type -> event_type (High) | Payment Method -> payment_method (High) | is_fraud -> label (High) | Transaction ID -> transaction_id (High) | Qty -> quantity (High) | Discounts -> discount_amount (High) | Location -> location (High) | Employee ID -> employee_id (High) | SKU -> sku (High) | Net Sales -> net_amount (High)
not used: none
values that failed to parse: none
analysis: ok (1.8s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 32 alerts {'High risk': 16, 'Statistical anomaly': 16}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10

## S10 negatives mixed '(35.00)' and '-35', commas
file: variants/S10.csv
loaded: yes, 23,478 rows x 12 cols
mapping: Date -> date (High) | Time -> time (High) | Event Type -> event_type (High) | Payment Method -> payment_method (High) | is_fraud -> label (High) | Transaction ID -> transaction_id (High) | Qty -> quantity (High) | Discounts -> discount_amount (High) | Location -> location (High) | Employee ID -> employee_id (High) | SKU -> sku (High) | Net Sales -> net_amount (High)
not used: none
values that failed to parse: none
analysis: ok (1.7s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 32 alerts {'High risk': 16, 'Statistical anomaly': 16}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10

## S11 dates '31-Dec-2025' + time in one column
file: variants/S11.csv
loaded: yes, 23,478 rows x 11 cols
mapping: Timestamp -> timestamp (High) | Event Type -> event_type (High) | Payment Method -> payment_method (High) | is_fraud -> label (High) | Transaction ID -> transaction_id (High) | Qty -> quantity (High) | Discounts -> discount_amount (High) | Location -> location (High) | Employee ID -> employee_id (High) | SKU -> sku (High) | Net Sales -> net_amount (High)
not used: none
values that failed to parse: none
analysis: ok (2.3s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 32 alerts {'High risk': 16, 'Statistical anomaly': 16}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10

## S12 month-first US dates '12/31/2025'
file: variants/S12.csv
loaded: yes, 23,478 rows x 12 cols
mapping: Date -> date (High) | Time -> time (High) | Event Type -> event_type (High) | Payment Method -> payment_method (High) | is_fraud -> label (High) | Transaction ID -> transaction_id (High) | Qty -> quantity (High) | Discounts -> discount_amount (High) | Location -> location (High) | Employee ID -> employee_id (High) | SKU -> sku (High) | Net Sales -> net_amount (High)
not used: none
values that failed to parse: none
analysis: ok (1.8s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 32 alerts {'High risk': 16, 'Statistical anomaly': 16}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10

## S13 Windows-1256 (Arabic ANSI) encoding
file: variants/S13.csv
loaded: yes, 23,478 rows x 12 cols
mapping: نوع العملية -> event_type (High) | طريقة الدفع -> payment_method (High) | is_fraud -> label (High) | التاريخ -> date (High) | الوقت -> time (High) | رقم الفاتورة -> transaction_id (High) | الكمية -> quantity (High) | الخصم -> discount_amount (High) | رمز الصنف -> sku (High) | الفرع -> location (Medium) | المبلغ -> net_amount (Medium) | الموظف -> employee_id (Low)
not used: none
values that failed to parse: none
analysis: ok (1.6s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 31 alerts {'Statistical anomaly': 16, 'High risk': 15}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10

## S14 .xlsx with real date cells
file: variants/S14.xlsx
loaded: yes, 23,478 rows x 12 cols
mapping: Date -> date (High) | Time -> time (High) | Event Type -> event_type (High) | Payment Method -> payment_method (High) | is_fraud -> label (High) | Transaction ID -> transaction_id (High) | Qty -> quantity (High) | Discounts -> discount_amount (High) | Location -> location (High) | Employee ID -> employee_id (High) | SKU -> sku (High) | Net Sales -> net_amount (High)
not used: none
values that failed to parse: none
analysis: ok (1.5s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 32 alerts {'High risk': 16, 'Statistical anomaly': 16}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10

## S15 .xlsx with Excel serial dates (45292)
file: variants/S15.xlsx
loaded: yes, 23,478 rows x 12 cols
mapping: Time -> time (High) | Event Type -> event_type (High) | Payment Method -> payment_method (High) | is_fraud -> label (High) | Transaction ID -> transaction_id (High) | Qty -> quantity (High) | Discounts -> discount_amount (High) | Location -> location (High) | Employee ID -> employee_id (High) | SKU -> sku (High) | Net Sales -> net_amount (High) | Date -> date (High)
not used: none
values that failed to parse: none
analysis: ok (1.5s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 32 alerts {'High risk': 16, 'Statistical anomaly': 16}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10

## S16 .xlsx Arabic headers + Arabic text
file: variants/S16.xlsx
loaded: yes, 23,478 rows x 12 cols
mapping: نوع العملية -> event_type (High) | طريقة الدفع -> payment_method (High) | is_fraud -> label (High) | التاريخ -> date (High) | الوقت -> time (High) | رقم الفاتورة -> transaction_id (High) | الكمية -> quantity (High) | الخصم -> discount_amount (High) | رمز الصنف -> sku (High) | الفرع -> location (Medium) | المبلغ -> net_amount (Medium) | الموظف -> employee_id (Low)
not used: none
values that failed to parse: none
analysis: ok (1.7s)
  transaction: 13,805 records, 69 alerts {'High risk': 48, 'Statistical anomaly': 21}
  employee_day: 2,281 records, 31 alerts {'Statistical anomaly': 16, 'High risk': 15}
vs clean: transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10

## B00 clean PaySim, UTF-8
file: variants/B00.csv
loaded: yes, 30,000 rows x 11 cols
mapping: step -> step (High) | type -> tx_type (High) | nameOrig -> account_id (High) | oldbalanceOrg -> balance_before (High) | newbalanceOrig -> balance_after (High) | nameDest -> receiver_id (High) | oldbalanceDest -> receiver_balance_before (High) | newbalanceDest -> receiver_balance_after (High) | isFlaggedFraud -> system_flag (High) | isFraud -> label (High) | amount -> amount (High)
not used: none
values that failed to parse: none
analysis: ok (3.9s)
  payment: 30,000 records, 90 alerts {'Statistical anomaly': 80, 'High risk': 10}, recall 86%, precision 17%
vs clean: payment: 30,000 rec (clean 30,000), 90 alerts (clean 90), IDENTICAL, top-10 same 10/10

## B01 Arabic headers
file: variants/B01.csv
loaded: yes, 30,000 rows x 11 cols
mapping: الساعة -> step (High) | نوع العملية -> tx_type (High) | الحساب -> account_id (High) | الرصيد قبل -> balance_before (High) | الرصيد بعد -> balance_after (High) | المستفيد -> receiver_id (High) | رصيد المستفيد قبل -> receiver_balance_before (High) | رصيد المستفيد بعد -> receiver_balance_after (High) | isFlaggedFraud -> system_flag (High) | isFraud -> label (High) | المبلغ -> amount (Medium)
not used: none
values that failed to parse: none
analysis: ok (4.0s)
  payment: 30,000 records, 90 alerts {'Statistical anomaly': 80, 'High risk': 10}, recall 86%, precision 17%
vs clean: payment: 30,000 rec (clean 30,000), 90 alerts (clean 90), IDENTICAL, top-10 same 10/10

## B02 Arabic headers + Arabic transaction types
file: variants/B02.csv
loaded: yes, 30,000 rows x 11 cols
mapping: الساعة -> step (High) | نوع العملية -> tx_type (High) | الحساب -> account_id (High) | الرصيد قبل -> balance_before (High) | الرصيد بعد -> balance_after (High) | المستفيد -> receiver_id (High) | رصيد المستفيد قبل -> receiver_balance_before (High) | رصيد المستفيد بعد -> receiver_balance_after (High) | isFlaggedFraud -> system_flag (High) | isFraud -> label (High) | المبلغ -> amount (Medium)
not used: none
values that failed to parse: none
analysis: ok (3.9s)
  payment: 30,000 records, 90 alerts {'Statistical anomaly': 80, 'High risk': 10}, recall 86%, precision 17%
vs clean: payment: 30,000 rec (clean 30,000), 90 alerts (clean 90), IDENTICAL, top-10 same 10/10

## B03 Arabic-Indic digits + 'د.أ' in all money columns
file: variants/B03.csv
loaded: yes, 30,000 rows x 11 cols
mapping: step -> step (High) | type -> tx_type (High) | nameOrig -> account_id (High) | oldbalanceOrg -> balance_before (High) | newbalanceOrig -> balance_after (High) | nameDest -> receiver_id (High) | oldbalanceDest -> receiver_balance_before (High) | newbalanceDest -> receiver_balance_after (High) | isFlaggedFraud -> system_flag (High) | isFraud -> label (High) | amount -> amount (High)
not used: none
values that failed to parse: none
analysis: ok (4.3s)
  payment: 30,000 records, 90 alerts {'Statistical anomaly': 80, 'High risk': 10}, recall 86%, precision 17%
vs clean: payment: 30,000 rec (clean 30,000), 90 alerts (clean 90), IDENTICAL, top-10 same 10/10

## B04 European '1.250,50', semicolon ';'
file: variants/B04.csv
loaded: yes, 30,000 rows x 11 cols
mapping: step -> step (High) | type -> tx_type (High) | nameOrig -> account_id (High) | oldbalanceOrg -> balance_before (High) | newbalanceOrig -> balance_after (High) | nameDest -> receiver_id (High) | oldbalanceDest -> receiver_balance_before (High) | newbalanceDest -> receiver_balance_after (High) | isFlaggedFraud -> system_flag (High) | isFraud -> label (High) | amount -> amount (High)
not used: none
values that failed to parse: none
analysis: ok (4.4s)
  payment: 30,000 records, 90 alerts {'Statistical anomaly': 80, 'High risk': 10}, recall 86%, precision 17%
vs clean: payment: 30,000 rec (clean 30,000), 90 alerts (clean 90), IDENTICAL, top-10 same 10/10

## B05 .xlsx
file: variants/B05.xlsx
loaded: yes, 30,000 rows x 11 cols
mapping: step -> step (High) | type -> tx_type (High) | nameOrig -> account_id (High) | oldbalanceOrg -> balance_before (High) | newbalanceOrig -> balance_after (High) | nameDest -> receiver_id (High) | oldbalanceDest -> receiver_balance_before (High) | newbalanceDest -> receiver_balance_after (High) | isFlaggedFraud -> system_flag (High) | isFraud -> label (High) | amount -> amount (High)
not used: none
values that failed to parse: none
analysis: ok (3.7s)
  payment: 30,000 records, 90 alerts {'Statistical anomaly': 80, 'High risk': 10}, recall 86%, precision 17%
vs clean: payment: 30,000 rec (clean 30,000), 90 alerts (clean 90), IDENTICAL, top-10 same 10/10

# SUMMARY
S00 clean English, ISO dates, UTF-8 || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10
S01 UTF-8 with BOM || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10
S02 Arabic headers + Arabic text values || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10
S03 Arabic + 'JOD 1,250.50' / 'JOD (35.00)' || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10
S04 Arabic + suffix '35.00 د.أ', negatives '-35' || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10
S05 Arabic-Indic digits in amounts, qty, dates, times || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10
S06 Arabic-Indic digits, but times in Latin digits || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10
S07 European '1.250,50', semicolon ';' || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10
S08 European, whole numbers as '1.250' (no ,00) || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10
S09 amounts with spaces '1 250.50', tab-delimited || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10
S10 negatives mixed '(35.00)' and '-35', commas || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10
S11 dates '31-Dec-2025' + time in one column || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10
S12 month-first US dates '12/31/2025' || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10
S13 Windows-1256 (Arabic ANSI) encoding || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10
S14 .xlsx with real date cells || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10
S15 .xlsx with Excel serial dates (45292) || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 32 alerts (clean 32), IDENTICAL, top-10 same 10/10
S16 .xlsx Arabic headers + Arabic text || yes || ok || 0 || transaction: 13,805 rec (clean 13,805), 69 alerts (clean 69), IDENTICAL, top-10 same 10/10; employee_day: 2,281 rec (clean 2,281), 31 alerts (clean 32), overlap 0%, top-10 same 0/10
B00 clean PaySim, UTF-8 || yes || ok || 0 || payment: 30,000 rec (clean 30,000), 90 alerts (clean 90), IDENTICAL, top-10 same 10/10
B01 Arabic headers || yes || ok || 0 || payment: 30,000 rec (clean 30,000), 90 alerts (clean 90), IDENTICAL, top-10 same 10/10
B02 Arabic headers + Arabic transaction types || yes || ok || 0 || payment: 30,000 rec (clean 30,000), 90 alerts (clean 90), IDENTICAL, top-10 same 10/10
B03 Arabic-Indic digits + 'د.أ' in all money columns || yes || ok || 0 || payment: 30,000 rec (clean 30,000), 90 alerts (clean 90), IDENTICAL, top-10 same 10/10
B04 European '1.250,50', semicolon ';' || yes || ok || 0 || payment: 30,000 rec (clean 30,000), 90 alerts (clean 90), IDENTICAL, top-10 same 10/10
B05 .xlsx || yes || ok || 0 || payment: 30,000 rec (clean 30,000), 90 alerts (clean 90), IDENTICAL, top-10 same 10/10