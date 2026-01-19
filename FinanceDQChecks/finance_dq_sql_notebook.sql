-- ==============================================================================
-- FINANCE DATA QUALITY ASSESSMENT - SQL NOTEBOOK
-- Low Maturity Baseline
-- ==============================================================================
-- This notebook covers essential data quality checks for financial datasets
-- Focus areas: transactions, accounts, GL entries, and master data
-- ==============================================================================

-- Setup: Assume tables exist (accounts, transactions, general_ledger, customers)
-- Run each section separately to identify quality issues

-- ============================================================================
-- SECTION 1: COMPLETENESS CHECKS
-- ============================================================================
-- Identify missing or NULL values in critical financial fields

-- Check 1.1: NULL values in transaction amounts
SELECT 
    COUNT(*) as total_records,
    SUM(CASE WHEN transaction_amount IS NULL THEN 1 ELSE 0 END) as null_amounts,
    ROUND(100.0 * SUM(CASE WHEN transaction_amount IS NULL THEN 1 ELSE 0 END) / 
          COUNT(*), 2) as null_percentage
FROM transactions;

-- Check 1.2: NULL values in critical account fields
SELECT 
    account_id,
    COUNT(*) as record_count,
    SUM(CASE WHEN account_number IS NULL THEN 1 ELSE 0 END) as null_account_numbers,
    SUM(CASE WHEN account_name IS NULL THEN 1 ELSE 0 END) as null_account_names,
    SUM(CASE WHEN account_balance IS NULL THEN 1 ELSE 0 END) as null_balances
FROM accounts
GROUP BY account_id
HAVING SUM(CASE WHEN account_number IS NULL THEN 1 ELSE 0 END) > 0
   OR SUM(CASE WHEN account_name IS NULL THEN 1 ELSE 0 END) > 0
   OR SUM(CASE WHEN account_balance IS NULL THEN 1 ELSE 0 END) > 0;

-- Check 1.3: Missing transaction dates
SELECT 
    COUNT(*) as records_with_null_dates,
    MIN(transaction_date) as earliest_date,
    MAX(transaction_date) as latest_date
FROM transactions
WHERE transaction_date IS NULL;

-- ============================================================================
-- SECTION 2: ACCURACY & VALIDATION CHECKS
-- ============================================================================
-- Verify data types and value ranges

-- Check 2.1: Negative amounts in debit-only accounts
SELECT 
    account_id,
    account_name,
    COUNT(*) as negative_transactions,
    MIN(transaction_amount) as lowest_amount
FROM transactions t
JOIN accounts a ON t.account_id = a.account_id
WHERE t.transaction_amount < 0
  AND a.account_type = 'Asset'  -- Assets should typically not have negative amounts
GROUP BY account_id, account_name
ORDER BY negative_transactions DESC;

-- Check 2.2: Out-of-range account balances (data entry errors)
SELECT 
    account_id,
    account_name,
    account_balance,
    CASE 
        WHEN account_balance > 999999999 THEN 'SUSPICIOUSLY HIGH'
        WHEN account_balance < -999999999 THEN 'SUSPICIOUSLY LOW'
        ELSE 'NORMAL'
    END as balance_status
FROM accounts
WHERE ABS(account_balance) > 999999999
ORDER BY ABS(account_balance) DESC;

-- Check 2.3: Invalid transaction types
SELECT 
    transaction_type,
    COUNT(*) as count
FROM transactions
GROUP BY transaction_type
ORDER BY transaction_type;
-- Verify manually that all returned types are valid (e.g., 'DEBIT', 'CREDIT', 'TRANSFER')

-- Check 2.4: Invalid currency codes
SELECT DISTINCT 
    currency_code,
    COUNT(*) as frequency
FROM transactions
WHERE currency_code NOT IN ('USD', 'EUR', 'GBP', 'JPY', 'CAD', 'AUD', 'CHF')
GROUP BY currency_code;

-- ============================================================================
-- SECTION 3: UNIQUENESS & DUPLICATE CHECKS
-- ============================================================================
-- Identify duplicate or non-unique records

-- Check 3.1: Duplicate transaction IDs
SELECT 
    transaction_id,
    COUNT(*) as occurrence_count,
    MIN(transaction_date) as first_occurrence,
    MAX(transaction_date) as last_occurrence
FROM transactions
GROUP BY transaction_id
HAVING COUNT(*) > 1
ORDER BY occurrence_count DESC;

-- Check 3.2: Duplicate account numbers
SELECT 
    account_number,
    COUNT(*) as occurrence_count,
    STRING_AGG(DISTINCT account_id::text, ', ') as account_ids
FROM accounts
GROUP BY account_number
HAVING COUNT(*) > 1;

-- Check 3.3: Exact duplicate transactions (all fields match)
SELECT 
    transaction_id,
    account_id,
    transaction_date,
    transaction_amount,
    COUNT(*) as duplicate_count
FROM transactions
GROUP BY transaction_id, account_id, transaction_date, transaction_amount
HAVING COUNT(*) > 1;

-- Check 3.4: Duplicate GL entries with same account and date
SELECT 
    account_id,
    transaction_date,
    debit_amount,
    credit_amount,
    COUNT(*) as frequency
FROM general_ledger
GROUP BY account_id, transaction_date, debit_amount, credit_amount
HAVING COUNT(*) > 1
ORDER BY frequency DESC;

-- ============================================================================
-- SECTION 4: CONSISTENCY & REFERENTIAL INTEGRITY
-- ============================================================================
-- Validate relationships between tables

-- Check 4.1: Orphaned transactions (accounts don't exist)
SELECT 
    COUNT(*) as orphaned_transaction_count,
    COUNT(DISTINCT t.account_id) as unique_missing_accounts
FROM transactions t
LEFT JOIN accounts a ON t.account_id = a.account_id
WHERE a.account_id IS NULL;

-- Check 4.2: GL entries with invalid accounts
SELECT 
    g.account_id,
    COUNT(*) as invalid_gl_entries
FROM general_ledger g
LEFT JOIN accounts a ON g.account_id = a.account_id
WHERE a.account_id IS NULL
GROUP BY g.account_id;

-- Check 4.3: Transactions with invalid customers
SELECT 
    t.customer_id,
    COUNT(*) as transaction_count
FROM transactions t
LEFT JOIN customers c ON t.customer_id = c.customer_id
WHERE c.customer_id IS NULL
GROUP BY t.customer_id;

-- Check 4.4: GL balance vs Account balance discrepancy
SELECT 
    a.account_id,
    a.account_name,
    a.account_balance as ledger_balance,
    COALESCE(SUM(g.debit_amount) - SUM(g.credit_amount), 0) as calculated_balance,
    ABS(a.account_balance - (COALESCE(SUM(g.debit_amount) - SUM(g.credit_amount), 0))) as discrepancy
FROM accounts a
LEFT JOIN general_ledger g ON a.account_id = g.account_id
GROUP BY a.account_id, a.account_name, a.account_balance
HAVING ABS(a.account_balance - (COALESCE(SUM(g.debit_amount) - SUM(g.credit_amount), 0))) > 0.01
ORDER BY discrepancy DESC;

-- ============================================================================
-- SECTION 5: TIMELINESS & STALENESS CHECKS
-- ============================================================================
-- Identify data freshness and staleness issues

-- Check 5.1: Stale transactions (no activity in last 30 days)
SELECT 
    COUNT(*) as stale_records,
    MIN(transaction_date) as oldest_transaction,
    MAX(transaction_date) as most_recent_transaction
FROM transactions
WHERE transaction_date < CURRENT_DATE - INTERVAL '30 days';

-- Check 5.2: Accounts with no recent transactions
SELECT 
    a.account_id,
    a.account_name,
    MAX(t.transaction_date) as last_activity,
    CURRENT_DATE - MAX(t.transaction_date) as days_inactive
FROM accounts a
LEFT JOIN transactions t ON a.account_id = t.account_id
GROUP BY a.account_id, a.account_name
HAVING CURRENT_DATE - MAX(t.transaction_date) > 90
   OR MAX(t.transaction_date) IS NULL
ORDER BY days_inactive DESC NULLS LAST;

-- Check 5.3: Future-dated transactions (data entry errors)
SELECT 
    COUNT(*) as future_transactions,
    MIN(transaction_date) as minimum_date,
    MAX(transaction_date) as maximum_date
FROM transactions
WHERE transaction_date > CURRENT_DATE;

-- Check 5.4: Last data refresh timestamp
SELECT 
    MAX(created_at) as last_refresh,
    COUNT(DISTINCT DATE(created_at)) as unique_refresh_dates
FROM transactions;

-- ============================================================================
-- SECTION 6: OUTLIER & ANOMALY DETECTION
-- ============================================================================
-- Identify unusual patterns and outliers

-- Check 6.1: Unusually large transactions
WITH transaction_stats AS (
    SELECT 
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY ABS(transaction_amount)) as q3,
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY ABS(transaction_amount)) as q1,
        AVG(ABS(transaction_amount)) as avg_amount,
        STDDEV(ABS(transaction_amount)) as std_amount
    FROM transactions
)
SELECT 
    t.transaction_id,
    t.account_id,
    t.transaction_amount,
    t.transaction_date,
    ts.avg_amount,
    ROUND((t.transaction_amount - ts.avg_amount) / NULLIF(ts.std_amount, 0), 2) as z_score
FROM transactions t, transaction_stats ts
WHERE ABS(t.transaction_amount) > (ts.avg_amount + 3 * ts.std_amount)
ORDER BY ABS(t.transaction_amount) DESC
LIMIT 100;

-- Check 6.2: Accounts with unusual balance changes
SELECT 
    account_id,
    transaction_date,
    transaction_amount,
    LAG(transaction_amount) OVER (PARTITION BY account_id ORDER BY transaction_date) as prev_amount,
    ABS(transaction_amount - LAG(transaction_amount) OVER (PARTITION BY account_id ORDER BY transaction_date)) as amount_change,
    CASE 
        WHEN ABS(transaction_amount - LAG(transaction_amount) OVER (PARTITION BY account_id ORDER BY transaction_date)) > 10000 THEN 'LARGE_JUMP'
        ELSE 'NORMAL'
    END as anomaly_flag
FROM transactions
WHERE CASE 
    WHEN ABS(transaction_amount - LAG(transaction_amount) OVER (PARTITION BY account_id ORDER BY transaction_date)) > 10000 THEN TRUE
    ELSE FALSE
END
ORDER BY transaction_date DESC;

-- Check 6.3: Transactions with zero or suspiciously small amounts
SELECT 
    COUNT(*) as zero_amount_transactions,
    SUM(CASE WHEN transaction_amount = 0 THEN 1 ELSE 0 END) as exactly_zero,
    SUM(CASE WHEN ABS(transaction_amount) < 0.01 AND transaction_amount != 0 THEN 1 ELSE 0 END) as near_zero
FROM transactions;

-- ============================================================================
-- SECTION 7: DATA FORMAT & PATTERN CHECKS
-- ============================================================================
-- Validate specific data formats

-- Check 7.1: Invalid account numbers (format check)
SELECT 
    account_number,
    COUNT(*) as frequency
FROM accounts
WHERE LENGTH(account_number) NOT IN (8, 9, 10)  -- Adjust based on your format
   OR account_number ~ '[^0-9-]'  -- Contains non-numeric except dash
ORDER BY frequency DESC;

-- Check 7.2: Invalid GL codes (assuming format like "1000-100-10")
SELECT 
    COUNT(*) as invalid_codes
FROM general_ledger
WHERE gl_code NOT REGEXP '^[0-9]{4}-[0-9]{3}-[0-9]{2}$';

-- Check 7.3: Invalid email formats in customer table
SELECT 
    customer_id,
    customer_email,
    COUNT(*) as occurrence
FROM customers
WHERE customer_email NOT LIKE '%@%.%'
   OR customer_email LIKE ' %'
   OR customer_email LIKE '% '
GROUP BY customer_id, customer_email;

-- ============================================================================
-- SECTION 8: SUMMARY QUALITY SCORECARD
-- ============================================================================
-- Overall data quality metrics

SELECT 
    'Transactions' as table_name,
    COUNT(*) as total_records,
    SUM(CASE WHEN transaction_id IS NULL THEN 1 ELSE 0 END) as null_ids,
    SUM(CASE WHEN transaction_amount IS NULL THEN 1 ELSE 0 END) as null_amounts,
    SUM(CASE WHEN transaction_date IS NULL THEN 1 ELSE 0 END) as null_dates,
    ROUND(100.0 * (1 - (SUM(CASE WHEN transaction_id IS NULL OR transaction_amount IS NULL THEN 1 ELSE 0 END) / COUNT(*))), 2) as completeness_score
FROM transactions

UNION ALL

SELECT 
    'Accounts' as table_name,
    COUNT(*) as total_records,
    SUM(CASE WHEN account_id IS NULL THEN 1 ELSE 0 END) as null_ids,
    SUM(CASE WHEN account_number IS NULL THEN 1 ELSE 0 END) as null_account_numbers,
    SUM(CASE WHEN account_balance IS NULL THEN 1 ELSE 0 END) as null_balances,
    ROUND(100.0 * (1 - (SUM(CASE WHEN account_id IS NULL OR account_number IS NULL THEN 1 ELSE 0 END) / COUNT(*))), 2) as completeness_score
FROM accounts;

-- ============================================================================
-- SECTION 9: DATA QUALITY ISSUES LOG
-- ============================================================================
-- Create a table to track identified issues (run this once to create)

CREATE TABLE IF NOT EXISTS dq_issues_log (
    issue_id SERIAL PRIMARY KEY,
    check_name VARCHAR(255),
    table_name VARCHAR(100),
    issue_description TEXT,
    affected_record_count INT,
    severity VARCHAR(20),  -- 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    remediation_status VARCHAR(50) DEFAULT 'OPEN',
    remediation_notes TEXT
);

-- Sample issue logging
-- INSERT INTO dq_issues_log (check_name, table_name, issue_description, affected_record_count, severity)
-- VALUES ('NULL Values in Amount', 'transactions', '142 transactions have NULL amounts', 142, 'CRITICAL');

-- ============================================================================
-- END OF SQL NOTEBOOK
-- ============================================================================
