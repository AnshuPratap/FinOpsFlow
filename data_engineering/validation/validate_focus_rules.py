# TEST_ONLY: This script belongs to the 1,000-row sample workflow, not main analysis.

import json
import pandas as pd
import pyarrow.parquet as pq
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "focus_sample_focus1.parquet"
)

REPORT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "focus_validation_issues.csv"
)

table = pq.read_table(INPUT_FILE)
df = table.to_pandas()

issues = []

def missing(column):
    values = df[column]
    return (
        values.isna()
        | values.astype("string").str.strip().eq("").fillna(False)
    )

def add_issue(rule, mask, description):
    count = int(mask.sum())

    if count > 0:
        for index in df.index[mask][:20]:
            issues.append({
                "row": int(index),
                "x_Id": df.loc[index, "x_Id"],
                "rule": rule,
                "description": description
            })

    print(f"{rule}: {count} issue(s)")

print("========== FOCUS 1.0 BUSINESS RULE VALIDATION ==========")
print("Rows:", len(df))

# 1. Mandatory non-null fields
print("\n--- Mandatory fields ---")

for column in [
    "BilledCost",
    "BillingAccountId",
    "BillingCurrency",
    "BillingPeriodStart",
    "BillingPeriodEnd",
    "ChargeCategory",
    "ChargePeriodStart",
    "ChargePeriodEnd",
    "EffectiveCost"
]:
    add_issue(
        f"{column}_NOT_NULL",
        missing(column),
        f"{column} must not be null."
    )

# 2. ChargeCategory allowed values
print("\n--- Charge category ---")

allowed_categories = {
    "Usage", "Purchase", "Tax", "Credit", "Adjustment"
}

add_issue(
    "INVALID_CHARGE_CATEGORY",
    ~df["ChargeCategory"].isin(allowed_categories),
    "ChargeCategory has an unsupported value."
)

# 3. ChargeClass allowed value
print("\n--- Charge class ---")

invalid_charge_class = (
    ~missing("ChargeClass")
    & (df["ChargeClass"] != "Correction")
)

add_issue(
    "INVALID_CHARGE_CLASS",
    invalid_charge_class,
    "ChargeClass must be null or Correction."
)

# 4. ChargeFrequency
print("\n--- Charge frequency ---")

allowed_frequencies = {
    "One-Time", "Recurring", "Usage-Based"
}

add_issue(
    "CHARGE_FREQUENCY_NULL",
    missing("ChargeFrequency"),
    "ChargeFrequency must not be null."
)

add_issue(
    "INVALID_CHARGE_FREQUENCY",
    ~missing("ChargeFrequency")
    & ~df["ChargeFrequency"].isin(allowed_frequencies),
    "ChargeFrequency has an unsupported value."
)

add_issue(
    "PURCHASE_USAGE_BASED",
    (df["ChargeCategory"] == "Purchase")
    & (df["ChargeFrequency"] == "Usage-Based"),
    "Purchase charges cannot have Usage-Based frequency."
)

# 5. PricingCategory
print("\n--- Pricing category ---")

allowed_pricing = {
    "Standard", "Committed", "Dynamic", "Other"
}

pricing_present = ~missing("PricingCategory")
correction = df["ChargeClass"].eq("Correction")

pricing_required = (
    ~correction
    & df["ChargeCategory"].isin(["Usage", "Purchase"])
)

add_issue(
    "PRICING_CATEGORY_REQUIRED",
    pricing_required & ~pricing_present,
    "PricingCategory is required for this charge."
)

add_issue(
    "PRICING_CATEGORY_TAX",
    (df["ChargeCategory"] == "Tax") & pricing_present,
    "PricingCategory must be null for Tax charges."
)

add_issue(
    "INVALID_PRICING_CATEGORY",
    pricing_present & ~df["PricingCategory"].isin(allowed_pricing),
    "PricingCategory has an unsupported value."
)

# 6. Commitment discount consistency
print("\n--- Commitment discount fields ---")

commitment_id_missing = missing("CommitmentDiscountId")
commitment_category_missing = missing("CommitmentDiscountCategory")
commitment_status_missing = missing("CommitmentDiscountStatus")

add_issue(
    "COMMITMENT_CATEGORY_WITHOUT_ID",
    commitment_id_missing & ~commitment_category_missing,
    "CommitmentDiscountCategory must be null without an ID."
)

add_issue(
    "COMMITMENT_CATEGORY_REQUIRED",
    ~commitment_id_missing & commitment_category_missing,
    "CommitmentDiscountCategory is required when an ID exists."
)

add_issue(
    "INVALID_COMMITMENT_CATEGORY",
    ~commitment_category_missing
    & ~df["CommitmentDiscountCategory"].isin({"Spend", "Usage"}),
    "CommitmentDiscountCategory must be Spend or Usage."
)

add_issue(
    "COMMITMENT_STATUS_WITHOUT_ID",
    commitment_id_missing & ~commitment_status_missing,
    "CommitmentDiscountStatus must be null without an ID."
)

add_issue(
    "COMMITMENT_STATUS_REQUIRED",
    ~commitment_id_missing
    & (df["ChargeCategory"] == "Usage")
    & commitment_status_missing,
    "CommitmentDiscountStatus is required for commitment Usage rows."
)

add_issue(
    "INVALID_COMMITMENT_STATUS",
    ~commitment_status_missing
    & ~df["CommitmentDiscountStatus"].isin({"Used", "Unused"}),
    "CommitmentDiscountStatus must be Used or Unused."
)

# 7. Tags JSON object check
print("\n--- Tags JSON ---")

def valid_tags(value):
    if pd.isna(value):
        return True

    try:
        parsed = json.loads(value)
        return isinstance(parsed, dict)
    except (ValueError, TypeError):
        return False

invalid_tags = ~df["Tags"].apply(valid_tags)

add_issue(
    "INVALID_TAGS_JSON",
    invalid_tags,
    "Tags must contain a valid JSON object or null."
)

# 8. Date period ordering
print("\n--- Date validation ---")

add_issue(
    "INVALID_BILLING_PERIOD",
    df["BillingPeriodStart"] >= df["BillingPeriodEnd"],
    "BillingPeriodStart must be earlier than BillingPeriodEnd."
)

add_issue(
    "INVALID_CHARGE_PERIOD",
    df["ChargePeriodStart"] >= df["ChargePeriodEnd"],
    "ChargePeriodStart must be earlier than ChargePeriodEnd."
)


# Always regenerate the report, even when there are zero issues
report = pd.DataFrame(
    issues,
    columns=["row", "x_Id", "rule", "description"]
)

report.to_csv(REPORT_FILE, index=False)

print("\n========== FINAL REPORT ==========")

if report.empty:
    print("No issues found in the checked rules.")
else:
    print("Issues found:", len(report))

print("Report saved:", REPORT_FILE)
print("Rows checked:", len(df))
print("Validation completed.")

