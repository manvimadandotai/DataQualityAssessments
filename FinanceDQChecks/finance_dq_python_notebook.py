# ==============================================================================
# FINANCE DATA QUALITY ASSESSMENT - PYTHON NOTEBOOK
# Low Maturity Baseline
# ==============================================================================
# This notebook covers essential data quality checks for financial datasets
# Libraries: pandas, numpy, sqlalchemy, matplotlib
# ==============================================================================

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import seaborn as sns
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

# Database connection (adjust as needed)
# from sqlalchemy import create_engine
# engine = create_engine('postgresql://user:password@localhost:5432/finance_db')

# For demonstration, we'll load from CSV/Parquet files
# transactions_df = pd.read_csv('transactions.csv')
# accounts_df = pd.read_csv('accounts.csv')
# general_ledger_df = pd.read_csv('general_ledger.csv')
# customers_df = pd.read_csv('customers.csv')

# OR load from parquet
transactions_df = pd.read_parquet('transactions.parquet')
accounts_df = pd.read_parquet('accounts.parquet')
general_ledger_df = pd.read_parquet('general_ledger.parquet')
customers_df = pd.read_parquet('customers.parquet')

print("=" * 80)
print("FINANCE DATA QUALITY ASSESSMENT - PYTHON NOTEBOOK")
print("=" * 80)

# ==============================================================================
# SECTION 1: DATA OVERVIEW & BASIC STATISTICS
# ==============================================================================
print("\n### SECTION 1: DATA OVERVIEW ###\n")

print("Transactions Dataset:")
print(f"  - Shape: {transactions_df.shape}")
print(f"  - Columns: {list(transactions_df.columns)}")
print(f"  - Date Range: {transactions_df['transaction_date'].min()} to {transactions_df['transaction_date'].max()}")
print(f"  - Memory Usage: {transactions_df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")

print("\nAccounts Dataset:")
print(f"  - Shape: {accounts_df.shape}")
print(f"  - Columns: {list(accounts_df.columns)}")

# ==============================================================================
# SECTION 2: COMPLETENESS CHECKS
# ==============================================================================
print("\n" + "=" * 80)
print("SECTION 2: COMPLETENESS CHECKS")
print("=" * 80)

def check_null_values(df, table_name):
    """Check for NULL values across all columns"""
    print(f"\n{table_name} - NULL Value Analysis:")
    null_counts = df.isnull().sum()
    null_percentages = (null_counts / len(df) * 100).round(2)
    
    null_df = pd.DataFrame({
        'Column': null_counts.index,
        'Null_Count': null_counts.values,
        'Null_Percentage': null_percentages.values
    })
    null_df = null_df[null_df['Null_Count'] > 0].sort_values('Null_Count', ascending=False)
    
    if len(null_df) > 0:
        print(null_df.to_string(index=False))
    else:
        print("  ✓ No NULL values found")
    
    return null_df

# Check all dataframes
null_transactions = check_null_values(transactions_df, "Transactions")
null_accounts = check_null_values(accounts_df, "Accounts")
null_gl = check_null_values(general_ledger_df, "General Ledger")
null_customers = check_null_values(customers_df, "Customers")

# Critical fields check
print("\n\nCritical Fields Completeness:")
critical_fields = {
    'transactions': ['transaction_id', 'account_id', 'transaction_amount', 'transaction_date'],
    'accounts': ['account_id', 'account_number', 'account_balance'],
    'general_ledger': ['account_id', 'debit_amount', 'credit_amount']
}

for table_name, fields in critical_fields.items():
    df = eval(f'{table_name}_df')
    missing_critical = df[fields].isnull().any(axis=1).sum()
    print(f"  {table_name}: {missing_critical} records missing critical fields ({100*missing_critical/len(df):.2f}%)")

# ==============================================================================
# SECTION 3: ACCURACY & VALIDATION CHECKS
# ==============================================================================
print("\n" + "=" * 80)
print("SECTION 3: ACCURACY & VALIDATION CHECKS")
print("=" * 80)

# 3.1: Data type validation
print("\n3.1 Data Type Validation:")
print("\nTransactions data types:")
print(transactions_df.dtypes)

# Convert transaction_date to datetime if needed
transactions_df['transaction_date'] = pd.to_datetime(transactions_df['transaction_date'], errors='coerce')
general_ledger_df['transaction_date'] = pd.to_datetime(general_ledger_df['transaction_date'], errors='coerce')

# Check for failed conversions
failed_dates = transactions_df[transactions_df['transaction_date'].isnull()].shape[0]
print(f"\n  Date conversion failures: {failed_dates} records")

# 3.2: Negative amounts in debit-only accounts
print("\n3.2 Negative Amounts in Asset Accounts:")
asset_accounts = accounts_df[accounts_df['account_type'] == 'Asset']['account_id'].unique()
negative_in_assets = transactions_df[
    (transactions_df['account_id'].isin(asset_accounts)) & 
    (transactions_df['transaction_amount'] < 0)
]
print(f"  Found {len(negative_in_assets)} negative transactions in Asset accounts")
if len(negative_in_assets) > 0:
    print(negative_in_assets[['transaction_id', 'account_id', 'transaction_amount', 'transaction_date']].head())

# 3.3: Out-of-range account balances
print("\n3.3 Suspicious Account Balances:")
suspicious_balances = accounts_df[
    (accounts_df['account_balance'].abs() > 999999999) |
    (accounts_df['account_balance'].isna())
]
print(f"  Found {len(suspicious_balances)} suspicious balances")
if len(suspicious_balances) > 0:
    print(suspicious_balances[['account_id', 'account_name', 'account_balance']])

# 3.4: Invalid transaction types
print("\n3.4 Transaction Type Validation:")
valid_types = ['DEBIT', 'CREDIT', 'TRANSFER', 'ADJUSTMENT']
invalid_types = transactions_df[~transactions_df['transaction_type'].isin(valid_types)]
print(f"  Valid types: {valid_types}")
print(f"  Records with invalid types: {len(invalid_types)}")
if len(invalid_types) > 0:
    print("  Unique invalid values:", invalid_types['transaction_type'].unique())

# 3.5: Invalid currency codes
print("\n3.5 Currency Code Validation:")
valid_currencies = ['USD', 'EUR', 'GBP', 'JPY', 'CAD', 'AUD', 'CHF']
invalid_currencies = transactions_df[~transactions_df['currency_code'].isin(valid_currencies)]
print(f"  Valid currencies: {valid_currencies}")
print(f"  Records with invalid currencies: {len(invalid_currencies)}")
if len(invalid_currencies) > 0:
    print("  Invalid values:", invalid_currencies['currency_code'].value_counts())

# ==============================================================================
# SECTION 4: UNIQUENESS & DUPLICATE CHECKS
# ==============================================================================
print("\n" + "=" * 80)
print("SECTION 4: UNIQUENESS & DUPLICATE CHECKS")
print("=" * 80)

# 4.1: Duplicate transaction IDs
print("\n4.1 Duplicate Transaction IDs:")
duplicate_trans_ids = transactions_df[transactions_df.duplicated(subset=['transaction_id'], keep=False)]
print(f"  Found {len(duplicate_trans_ids)} duplicate transaction ID records")
if len(duplicate_trans_ids) > 0:
    dup_summary = duplicate_trans_ids['transaction_id'].value_counts()
    print("  Top duplicates:")
    print(dup_summary.head())

# 4.2: Duplicate account numbers
print("\n4.2 Duplicate Account Numbers:")
duplicate_acc_nums = accounts_df[accounts_df.duplicated(subset=['account_number'], keep=False)]
print(f"  Found {len(duplicate_acc_nums)} duplicate account number records")
if len(duplicate_acc_nums) > 0:
    print(duplicate_acc_nums[['account_id', 'account_number', 'account_name']])

# 4.3: Exact duplicate rows
print("\n4.3 Exact Duplicate Rows:")
exact_dup_trans = transactions_df.duplicated(keep=False).sum()
exact_dup_accounts = accounts_df.duplicated(keep=False).sum()
exact_dup_gl = general_ledger_df.duplicated(keep=False).sum()

print(f"  Transactions: {exact_dup_trans} duplicate rows")
print(f"  Accounts: {exact_dup_accounts} duplicate rows")
print(f"  General Ledger: {exact_dup_gl} duplicate rows")

# ==============================================================================
# SECTION 5: CONSISTENCY & REFERENTIAL INTEGRITY
# ==============================================================================
print("\n" + "=" * 80)
print("SECTION 5: CONSISTENCY & REFERENTIAL INTEGRITY")
print("=" * 80)

# 5.1: Orphaned transactions
print("\n5.1 Orphaned Transactions (Account doesn't exist):")
orphaned = transactions_df[~transactions_df['account_id'].isin(accounts_df['account_id'].unique())]
print(f"  Found {len(orphaned)} orphaned transactions")
if len(orphaned) > 0:
    print("  Unique missing accounts:")
    print(orphaned['account_id'].value_counts().head())

# 5.2: GL entries with invalid accounts
print("\n5.2 Invalid GL Entries (Account doesn't exist):")
invalid_gl = general_ledger_df[~general_ledger_df['account_id'].isin(accounts_df['account_id'].unique())]
print(f"  Found {len(invalid_gl)} GL entries with invalid accounts")
if len(invalid_gl) > 0:
    print(invalid_gl[['account_id']].value_counts().head())

# 5.3: Transactions with invalid customers
print("\n5.3 Transactions with Invalid Customers:")
invalid_customers = transactions_df[~transactions_df['customer_id'].isin(customers_df['customer_id'].unique())]
print(f"  Found {len(invalid_customers)} transactions with invalid customers")

# 5.4: GL Balance vs Account Balance Reconciliation
print("\n5.4 GL Balance vs Account Balance Discrepancy:")
gl_balances = general_ledger_df.groupby('account_id').agg({
    'debit_amount': 'sum',
    'credit_amount': 'sum'
}).reset_index()
gl_balances['calculated_balance'] = gl_balances['debit_amount'] - gl_balances['credit_amount']

balance_compare = accounts_df.merge(
    gl_balances, 
    on='account_id', 
    how='left'
)
balance_compare['discrepancy'] = abs(
    balance_compare['account_balance'] - balance_compare['calculated_balance'].fillna(0)
)

discrepancies = balance_compare[balance_compare['discrepancy'] > 0.01]
print(f"  Found {len(discrepancies)} accounts with balance discrepancies")
if len(discrepancies) > 0:
    print("\nTop discrepancies:")
    print(discrepancies[['account_id', 'account_name', 'account_balance', 'calculated_balance', 'discrepancy']].nlargest(5, 'discrepancy'))

# ==============================================================================
# SECTION 6: TIMELINESS & STALENESS CHECKS
# ==============================================================================
print("\n" + "=" * 80)
print("SECTION 6: TIMELINESS & STALENESS CHECKS")
print("=" * 80)

# 6.1: Stale data (no recent activity)
print("\n6.1 Stale Transaction Data (>30 days old):")
cutoff_date = pd.Timestamp.now() - timedelta(days=30)
stale = transactions_df[transactions_df['transaction_date'] < cutoff_date]
print(f"  Found {len(stale)} transactions older than 30 days")
print(f"  Oldest transaction: {transactions_df['transaction_date'].min()}")
print(f"  Most recent transaction: {transactions_df['transaction_date'].max()}")

# 6.2: Future-dated transactions
print("\n6.2 Future-Dated Transactions (Data entry errors):")
future = transactions_df[transactions_df['transaction_date'] > pd.Timestamp.now()]
print(f"  Found {len(future)} future-dated transactions")
if len(future) > 0:
    print(future[['transaction_id', 'transaction_date']].head())

# 6.3: Accounts with no recent activity
print("\n6.3 Inactive Accounts (>90 days with no transactions):")
account_last_activity = transactions_df.groupby('account_id')['transaction_date'].max()
accounts_df['last_activity'] = accounts_df['account_id'].map(account_last_activity)
accounts_df['days_inactive'] = (pd.Timestamp.now() - accounts_df['last_activity']).dt.days

inactive = accounts_df[accounts_df['days_inactive'] > 90]
print(f"  Found {len(inactive)} inactive accounts")
if len(inactive) > 0:
    print(inactive[['account_id', 'account_name', 'last_activity', 'days_inactive']].nlargest(5, 'days_inactive'))

# ==============================================================================
# SECTION 7: OUTLIER & ANOMALY DETECTION
# ==============================================================================
print("\n" + "=" * 80)
print("SECTION 7: OUTLIER & ANOMALY DETECTION")
print("=" * 80)

# 7.1: Unusually large transactions (using z-score)
print("\n7.1 Large Transaction Outliers (Z-score > 3):")
amounts = transactions_df['transaction_amount'].dropna()
mean_amount = amounts.mean()
std_amount = amounts.std()
z_scores = np.abs((transactions_df['transaction_amount'] - mean_amount) / std_amount)

outliers = transactions_df[z_scores > 3]
print(f"  Found {len(outliers)} statistical outliers")
if len(outliers) > 0:
    print("\nTop outliers:")
    print(outliers[['transaction_id', 'transaction_amount']].nlargest(10, 'transaction_amount'))

# 7.2: Zero or suspiciously small amounts
print("\n7.2 Zero and Near-Zero Amount Transactions:")
zero_amount = len(transactions_df[transactions_df['transaction_amount'] == 0])
near_zero = len(transactions_df[
    (transactions_df['transaction_amount'] != 0) & 
    (abs(transactions_df['transaction_amount']) < 0.01)
])
print(f"  Exactly zero: {zero_amount} transactions")
print(f"  Near zero (< $0.01): {near_zero} transactions")

# 7.3: Amount distribution analysis
print("\n7.3 Transaction Amount Distribution:")
print(f"  Mean: ${mean_amount:.2f}")
print(f"  Median: ${amounts.median():.2f}")
print(f"  Std Dev: ${std_amount:.2f}")
print(f"  Min: ${amounts.min():.2f}")
print(f"  Max: ${amounts.max():.2f}")
print(f"  Q1 (25%): ${amounts.quantile(0.25):.2f}")
print(f"  Q3 (75%): ${amounts.quantile(0.75):.2f}")

# ==============================================================================
# SECTION 8: DATA FORMAT & PATTERN CHECKS
# ==============================================================================
print("\n" + "=" * 80)
print("SECTION 8: DATA FORMAT & PATTERN CHECKS")
print("=" * 80)

# 8.1: Account number format validation
print("\n8.1 Account Number Format Validation:")
# Assuming format should be 8-10 digits
invalid_acct_format = accounts_df[
    (accounts_df['account_number'].astype(str).str.len() < 8) |
    (accounts_df['account_number'].astype(str).str.len() > 10) |
    (~accounts_df['account_number'].astype(str).str.isdigit())
]
print(f"  Found {len(invalid_acct_format)} accounts with invalid format")
if len(invalid_acct_format) > 0:
    print(invalid_acct_format[['account_number']].head())

# 8.2: Customer email format validation
print("\n8.2 Email Format Validation:")
def is_valid_email(email):
    if pd.isnull(email):
        return False
    return '@' in str(email) and '.' in str(email).split('@')[-1]

invalid_emails = customers_df[~customers_df['customer_email'].apply(is_valid_email)]
print(f"  Found {len(invalid_emails)} invalid emails")
if len(invalid_emails) > 0:
    print(invalid_emails[['customer_id', 'customer_email']].head())

# 8.3: GL code format (assuming format like "1000-100-10")
print("\n8.3 GL Code Format Validation:")
def is_valid_gl_code(code):
    if pd.isnull(code):
        return False
    parts = str(code).split('-')
    if len(parts) != 3:
        return False
    return all(p.isdigit() for p in parts)

invalid_gl_codes = general_ledger_df[~general_ledger_df['gl_code'].apply(is_valid_gl_code)]
print(f"  Found {len(invalid_gl_codes)} GL entries with invalid code format")

# ==============================================================================
# SECTION 9: DATA QUALITY SCORECARD & SUMMARY
# ==============================================================================
print("\n" + "=" * 80)
print("SECTION 9: DATA QUALITY SCORECARD")
print("=" * 80)

def calculate_quality_score(df, critical_fields):
    """Calculate completeness quality score"""
    if len(df) == 0:
        return 0
    
    null_count = df[critical_fields].isnull().any(axis=1).sum()
    duplicate_count = df.duplicated().sum()
    
    total_issues = null_count + duplicate_count
    score = (1 - (total_issues / len(df))) * 100
    return max(0, min(100, score))

print("\nData Quality Scores by Table:")
print("=" * 50)

scores = {}

trans_score = calculate_quality_score(
    transactions_df, 
    ['transaction_id', 'account_id', 'transaction_amount']
)
scores['Transactions'] = trans_score

acct_score = calculate_quality_score(
    accounts_df,
    ['account_id', 'account_number', 'account_balance']
)
scores['Accounts'] = acct_score

gl_score = calculate_quality_score(
    general_ledger_df,
    ['account_id', 'debit_amount', 'credit_amount']
)
scores['General Ledger'] = gl_score

cust_score = calculate_quality_score(
    customers_df,
    ['customer_id', 'customer_name']
)
scores['Customers'] = cust_score

for table, score in scores.items():
    status = "✓ GOOD" if score >= 90 else "⚠ FAIR" if score >= 70 else "✗ POOR"
    print(f"  {table:20s}: {score:6.2f}% {status}")

overall_score = np.mean(list(scores.values()))
print("=" * 50)
print(f"  {'OVERALL SCORE':20s}: {overall_score:6.2f}%")

# ==============================================================================
# SECTION 10: VISUALIZATION
# ==============================================================================
print("\n" + "=" * 80)
print("SECTION 10: VISUALIZATIONS")
print("=" * 80)

# Create visualizations
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Quality scores
ax = axes[0, 0]
tables = list(scores.keys())
scores_list = list(scores.values())
colors = ['green' if s >= 90 else 'orange' if s >= 70 else 'red' for s in scores_list]
ax.bar(tables, scores_list, color=colors)
ax.set_ylabel('Quality Score (%)')
ax.set_title('Data Quality Scores by Table')
ax.set_ylim([0, 100])
for i, v in enumerate(scores_list):
    ax.text(i, v + 2, f'{v:.1f}%', ha='center')

# Plot 2: Completeness by field
ax = axes[0, 1]
completeness_data = {
    'Transactions (critical)': 100 - (len(null_transactions) / len(transactions_df) * 100),
    'Accounts (critical)': 100 - (len(null_accounts) / len(accounts_df) * 100),
    'GL (critical)': 100 - (len(null_gl) / len(general_ledger_df) * 100)
}
ax.barh(list(completeness_data.keys()), list(completeness_data.values()), color='skyblue')
ax.set_xlabel('Completeness (%)')
ax.set_title('Field Completeness')
ax.set_xlim([0, 100])

# Plot 3: Issue type distribution
ax = axes[1, 0]
issue_types = {
    'Null Values': len(null_transactions) + len(null_accounts),
    'Duplicates': exact_dup_trans + exact_dup_accounts,
    'Integrity': len(orphaned) + len(invalid_gl),
    'Format': len(invalid_acct_format) + len(invalid_emails)
}
ax.pie(issue_types.values(), labels=issue_types.keys(), autopct='%1.1f%%')
ax.set_title('Distribution of Data Quality Issues')

# Plot 4: Transaction amount distribution (excluding extreme outliers)
ax = axes[1, 1]
q1, q3 = amounts.quantile([0.25, 0.75])
iqr = q3 - q1
filtered_amounts = amounts[
    (amounts >= q1 - 3*iqr) & (amounts <= q3 + 3*iqr)
]
ax.hist(filtered_amounts, bins=50, color='steelblue', edgecolor='black')
ax.set_xlabel('Transaction Amount ($)')
ax.set_ylabel('Frequency')
ax.set_title('Transaction Amount Distribution (Filtered)')

plt.tight_layout()
plt.savefig('dq_assessment_summary.png', dpi=300, bbox_inches='tight')
print("\n✓ Visualization saved as 'dq_assessment_summary.png'")

# ==============================================================================
# SECTION 11: EXPORT QUALITY REPORT
# ==============================================================================
print("\n" + "=" * 80)
print("SECTION 11: EXPORT QUALITY REPORT")
print("=" * 80)

# Create a summary report
report = {
    'Assessment Date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'Overall Quality Score': f"{overall_score:.2f}%",
    'Assessment Status': 'PASSED' if overall_score >= 70 else 'NEEDS ATTENTION',
    'Summary Findings': {
        'Null Values': len(null_transactions) + len(null_accounts) + len(null_gl),
        'Duplicates': exact_dup_trans + exact_dup_accounts + exact_dup_gl,
        'Referential Integrity Issues': len(orphaned) + len(invalid_gl) + len(invalid_customers),
        'Format Issues': len(invalid_acct_format) + len(invalid_emails) + len(invalid_gl_codes),
        'Outliers/Anomalies': len(outliers),
        'Balance Discrepancies': len(discrepancies)
    },
    'Critical Issues': {
        'Orphaned Transactions': len(orphaned),
        'Account-GL Balance Mismatch': len(discrepancies),
        'Invalid Transactions': len(invalid_types)
    }
}

# Export to JSON
import json
with open('dq_assessment_report.json', 'w') as f:
    json.dump(report, f, indent=2, default=str)
print("✓ Report exported to 'dq_assessment_report.json'")

# Export issues to CSV
issues_df = pd.DataFrame([
    {'Issue': 'Null Values', 'Count': len(null_transactions) + len(null_accounts) + len(null_gl), 'Severity': 'HIGH'},
    {'Issue': 'Duplicates', 'Count': exact_dup_trans + exact_dup_accounts + exact_dup_gl, 'Severity': 'MEDIUM'},
    {'Issue': 'Referential Integrity', 'Count': len(orphaned) + len(invalid_gl), 'Severity': 'CRITICAL'},
    {'Issue': 'Format Errors', 'Count': len(invalid_acct_format) + len(invalid_emails), 'Severity': 'MEDIUM'},
    {'Issue': 'Outliers', 'Count': len(outliers), 'Severity': 'LOW'},
    {'Issue': 'Balance Discrepancies', 'Count': len(discrepancies), 'Severity': 'CRITICAL'}
])
issues_df.to_csv('dq_issues_summary.csv', index=False)
print("✓ Issues exported to 'dq_issues_summary.csv'")

print("\n" + "=" * 80)
print("DATA QUALITY ASSESSMENT COMPLETE")
print("=" * 80)

# ==============================================================================
# END OF PYTHON NOTEBOOK
# ==============================================================================
