# Finance Data Quality Assessment - Quick Reference Guide

## Overview

This package contains two comprehensive notebooks for assessing data quality in financial systems at low maturity levels. Both notebooks follow the same assessment structure but are optimized for different workflows.

- **SQL Notebook**: For database-native analysis with PostgreSQL, MySQL, or similar systems
- **Python Notebook**: For flexible analysis using pandas, with visualization and export capabilities

## Key Dimensions Assessed

All notebooks evaluate data quality across these critical dimensions:

### 1. **Completeness** (30% weight)
- NULL/missing values in critical fields
- Required field population rates
- Example: Missing transaction amounts, NULL customer IDs

### 2. **Accuracy** (25% weight)
- Data type correctness
- Value range validation
- Business rule compliance
- Example: Negative amounts in asset accounts, invalid currency codes

### 3. **Uniqueness** (15% weight)
- Duplicate detection at row and field levels
- Primary key integrity
- Example: Duplicate transaction IDs, duplicate account numbers

### 4. **Consistency** (15% weight)
- Referential integrity
- Cross-table reconciliation
- Business logic alignment
- Example: Orphaned transactions, GL balance vs account balance mismatches

### 5. **Timeliness** (10% weight)
- Data freshness
- Staleness detection
- Expected update frequency
- Example: Last transaction date, inactive accounts

### 6. **Format & Validity** (5% weight)
- Pattern matching
- Format compliance
- Regular expression validation
- Example: Account number format, email validation

---

## SQL Notebook Usage

### Setup
1. Connect to your finance database (PostgreSQL, MySQL, etc.)
2. Ensure you have read access to: `transactions`, `accounts`, `general_ledger`, `customers`
3. Open `finance_dq_sql_notebook.sql`

### Running Sections
Each section can be executed independently:

```sql
-- Example: Check NULL values in transactions
SELECT * FROM orders_received WHERE order_number IS NULL;
```

Execute in your SQL editor (pgAdmin, MySQL Workbench, DBeaver, etc.)

### Key Sections

| Section | Focus | Key Checks |
|---------|-------|-----------|
| 1 | Completeness | NULL values, missing critical fields |
| 2 | Accuracy | Data types, ranges, business rules |
| 3 | Uniqueness | Duplicates, primary keys |
| 4 | Consistency | Foreign keys, reconciliation |
| 5 | Timeliness | Data freshness, staleness |
| 6 | Outliers | Statistical anomalies, Z-scores |
| 7 | Format | Pattern matching, validation |
| 8 | Scorecard | Overall quality metrics |
| 9 | Logging | Issue tracking (optional) |

### Output Format
- Result sets show affected records
- Count-based summaries for volume issues
- GROUP BY for category breakdowns

### Export Results
```sql
-- Export to CSV (varies by database)
-- PostgreSQL example:
COPY (SELECT ...) TO '/tmp/results.csv' WITH CSV HEADER;

-- Or use GUI tools to export result sets
```

---

## Python Notebook Usage

### Setup
1. Install required packages:
```bash
pip install pandas numpy sqlalchemy matplotlib seaborn
```

2. Prepare your data (choose one method):

**Option A: From CSV/Parquet files**
```python
transactions_df = pd.read_parquet('transactions.parquet')
accounts_df = pd.read_parquet('accounts.parquet')
```

**Option B: From database via SQLAlchemy**
```python
from sqlalchemy import create_engine
engine = create_engine('postgresql://user:password@localhost:5432/finance_db')
transactions_df = pd.read_sql('SELECT * FROM transactions', engine)
accounts_df = pd.read_sql('SELECT * FROM accounts', engine)
```

**Option C: From CSV**
```python
transactions_df = pd.read_csv('transactions.csv')
accounts_df = pd.read_csv('accounts.csv')
```

3. Run the notebook:
```bash
python finance_dq_python_notebook.py
```

### Output Files Generated
| File | Purpose |
|------|---------|
| `dq_assessment_summary.png` | Visual dashboard with 4 key charts |
| `dq_assessment_report.json` | Structured findings and scores |
| `dq_issues_summary.csv` | Summary of all issues found |

### Key Metrics Calculated
- **Quality Score**: 0-100% for each table
- **Completeness Rate**: % of non-null critical fields
- **Duplicate Count**: Exact row matches
- **Orphaned Records**: Foreign key violations
- **Balance Discrepancies**: GL vs Account reconciliation
- **Outlier Count**: Statistical anomalies (Z > 3)

### Customization

**Modify critical fields**:
```python
critical_fields = {
    'transactions': ['transaction_id', 'account_id', 'transaction_amount', 'transaction_date'],
    'accounts': ['account_id', 'account_number', 'account_balance']
}
```

**Adjust thresholds**:
```python
# Change outlier detection
z_score_threshold = 3  # Default 3, try 2 or 4
stale_data_days = 30   # Default 30 days
inactive_days = 90     # Default 90 days
```

**Add custom checks**:
```python
def custom_check(df):
    """Your business-specific validation"""
    return df[df['your_field'] > your_threshold]
```

---

## Common Issues & Remediation

### Issue: Orphaned Transactions
**Symptom**: Transactions reference non-existent accounts
**SQL Check**: 
```sql
SELECT * FROM transactions 
WHERE account_id NOT IN (SELECT account_id FROM accounts);
```
**Remediation**: 
1. Validate source data mapping
2. Implement foreign key constraints
3. Review ETL logic

### Issue: Duplicate Records
**Symptom**: Same transaction appears multiple times
**SQL Check**:
```sql
SELECT transaction_id, COUNT(*) 
FROM transactions 
GROUP BY transaction_id 
HAVING COUNT(*) > 1;
```
**Remediation**:
1. Identify root cause (ETL issue, manual entry)
2. Deduplicate dataset
3. Add uniqueness constraints

### Issue: Balance Discrepancy
**Symptom**: GL entries don't match account balances
**Root Causes**:
- Missing GL entries
- Unposted transactions
- Rounding differences
**Remediation**:
1. Reconcile GL entries
2. Check for pending transactions
3. Review rounding logic

### Issue: Stale Data
**Symptom**: No transactions for extended period
**Investigation**:
- System downtime?
- Source data stopped flowing?
- Incorrect filter in ETL?
**Remediation**:
- Verify data source health
- Check ETL job logs
- Implement data freshness monitoring

---

## Best Practices

### For Low Maturity Organizations

1. **Start Simple**
   - Begin with completeness checks
   - Identify most critical issues first
   - Build momentum with quick wins

2. **Establish Baseline**
   - Document current state
   - Identify critical data (Pareto principle)
   - Set improvement targets

3. **Automate Gradually**
   - Manual checks → Scheduled reports
   - Reports → Dashboards → Alerts
   - SQL scripts → Data quality tools

4. **Governance**
   - Define data owner roles
   - Create issue escalation process
   - Track remediation progress

5. **Monitoring**
   - Run assessments on schedule (weekly/monthly)
   - Track metrics over time
   - Alert on critical issues

### Integration with Existing Tools

**With dbt**:
```yaml
# In your dbt project
tests:
  - dbt_utils.recency:
      datepart: day
      interval: 30
```

**With Airflow**:
```python
from airflow import DAG
from airflow.operators.python import PythonOperator

dag = DAG('finance_dq_check', schedule_interval='0 1 * * *')  # Daily at 1am
run_assessment = PythonOperator(
    task_id='run_dq_assessment',
    python_callable=run_finance_dq_assessment,
    dag=dag
)
```

**With Great Expectations**:
```python
from great_expectations.dataset import PandasDataset

dataset = PandasDataset(transactions_df)
dataset.expect_column_values_to_not_be_null('transaction_id')
dataset.expect_column_values_to_be_in_set('currency_code', ['USD', 'EUR', 'GBP'])
```

---

## Data Model Assumptions

### Tables Expected

**transactions**
- transaction_id (PK)
- account_id (FK)
- customer_id (FK)
- transaction_amount
- transaction_date
- transaction_type (DEBIT, CREDIT, TRANSFER, etc.)
- currency_code (USD, EUR, etc.)

**accounts**
- account_id (PK)
- account_number (unique)
- account_name
- account_type (Asset, Liability, etc.)
- account_balance
- created_at

**general_ledger**
- account_id (FK)
- transaction_date
- debit_amount
- credit_amount
- gl_code
- description

**customers**
- customer_id (PK)
- customer_name
- customer_email
- customer_type

### Modify for Your Schema
Update column/table names in both notebooks to match your actual schema:

```python
# In Python notebook
transactions_df = transactions_df.rename(columns={
    'trans_id': 'transaction_id',
    'acct_id': 'account_id'
})
```

```sql
-- In SQL notebook
SELECT acct_id as account_id, trans_amount as transaction_amount ...
```

---

## Success Metrics

### Phase 1: Establish Baseline (Weeks 1-4)
- [ ] Run initial assessment
- [ ] Document current quality score
- [ ] Identify top 5 critical issues
- Target: 70%+ quality score

### Phase 2: Quick Wins (Months 1-2)
- [ ] Fix critical referential integrity issues
- [ ] Deduplicate key tables
- [ ] Implement validation rules
- Target: 80%+ quality score

### Phase 3: Sustainable Monitoring (Months 2+)
- [ ] Automate checks on schedule
- [ ] Create data quality dashboard
- [ ] Establish SLAs for data quality
- Target: 90%+ quality score maintained

---

## Support & Troubleshooting

### Python notebook won't run
```bash
# Update packages
pip install --upgrade pandas numpy sqlalchemy matplotlib

# Check Python version (3.7+)
python --version

# Run with verbose output
python -v finance_dq_python_notebook.py
```

### Database connection errors
```python
# Test connection
from sqlalchemy import create_engine, text
engine = create_engine('your_connection_string')
with engine.connect() as conn:
    result = conn.execute(text("SELECT 1"))
    print("Connection successful!")
```

### Memory issues with large datasets
```python
# Process in chunks
for chunk in pd.read_csv('large_file.csv', chunksize=10000):
    # Process chunk
    pass
```

---

## Roadmap: Next Steps

After using these notebooks:

1. **Implement a Data Quality Tool**
   - Great Expectations (Python-based)
   - Soda (lightweight, SQL-native)
   - dbt tests (for transformation layer)

2. **Build a Data Quality Dashboard**
   - Track metrics over time
   - Alert on degradation
   - Show improvement progress

3. **Establish Data Governance**
   - Assign data owners
   - Create data dictionary
   - Document quality standards

4. **Automate Remediation**
   - Quarantine bad data
   - Notify stakeholders
   - Track resolution SLAs

---

## References

- Framework used: Based on Data Quality Assessment Framework (DQAF) dimensions
- Outlier detection: Z-score method (3 standard deviations)
- Tools: Pandas, SQLAlchemy, Matplotlib
- Best practices: Industry standards for financial data governance

---

**Last Updated**: 2026-01-20
**Version**: 1.0
