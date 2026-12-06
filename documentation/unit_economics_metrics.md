# Unit Economics Metrics

## 1. Purpose

This document defines three proposed metrics to understand how cloud costs relate to application activity.

The proposed cost measure for Unit Economics is `EffectiveCost`. `BilledCost` will be used for invoice reconciliation.

## 2. Proposed Metrics and Formulas

All calculations should use allocated cloud cost for the same application, reporting date, and billing currency.

### 2.1 Cost per Active User

**Formula:**

Cost per Active User = Allocated Cloud Cost / Daily Active Users

This metric measures the cloud cost associated with each active user in an application for a reporting day.

### 2.2 Cost per API Call

**Formula:**

Cost per API Call = Allocated Cloud Cost / Total API Calls

This metric measures the cloud cost associated with each API call during the reporting period.

### 2.3 Daily Cloud Cost Change (%)

**Formula:**

Daily Cloud Cost Change (%) = ((Today's Cost - Previous Day's Cost) / Previous Day's Cost) × 100

This metric measures the percentage increase or decrease in cloud cost compared with the previous day.

## Worked Example

Assume the following costs are allocated to the same application, use the same billing currency, and follow the same reporting rules on both days.

| Metric | Previous Day | Current Day |
|---|---:|---:|
| Allocated cloud cost | ₹1,000 | ₹1,500 |
| Daily active users | 100 | 100 |
| Cost per active user | ₹10 | ₹15 |

**Cost per Active User**

- Previous day: ₹1,000 / 100 = **₹10**
- Current day: ₹1,500 / 100 = **₹15**
- Increase: ((₹15 - ₹10) / ₹10) × 100 = **50%**

**Daily Cloud Cost Change**

((₹1,500 - ₹1,000) / ₹1,000) × 100 = **50% increase**

Cost per API call cannot be calculated in this example because no API-call count was provided.

## 3. Reporting Rules and Requirements

- Use `EffectiveCost` as the proposed primary cost measure for Unit Economics.
- Use `BilledCost` for invoice reconciliation.
- Derive `UsageDate` from `ChargePeriodStart`.
- Use the same reporting date and timezone for billing and telemetry.
- Match billing costs and telemetry counts using the same application and reporting period.
- Apply the agreed cost allocation before calculating cost per active user or cost per API call.
- Keep costs separate by `BillingCurrency`. Do not combine different currencies without an approved conversion method.
- Use the same application scope, currency, cost measure, allocation method, and reporting calendar when comparing daily costs.
- Treat missing telemetry as unknown, not zero.
- If Daily Active Users or API Calls are zero, the corresponding cost-per metric is not calculable.
- If previous-day cost is zero or missing, Daily Cloud Cost Change (%) is not calculable.
- Flag missing billing or allocation data instead of silently treating it as zero.

## 4. Required Inputs

### Billing Data

| Field               | Purpose                                  |
| ------------------- | ---------------------------------------- |
| `EffectiveCost`     | Proposed cost measure for Unit Economics |
| `BilledCost`        | Invoice reconciliation                   |
| `BillingCurrency`   | Currency identification                  |
| `ChargePeriodStart` | Source for deriving `UsageDate`          |
| `ServiceName`       | Service-level cost analysis              |
| `ResourceId`        | Resource identification                  |

### Separate Telemetry Inputs

| Field           | Purpose                                         |
| --------------- | ----------------------------------------------- |
| `UsageDate`     | Match telemetry with the billing reporting date |
| `ApplicationId` | Identify the application                        |
| `ActiveUsers`   | Calculate cost per active user                  |
| `ApiCalls`      | Calculate cost per API call                     |
| `BusinessUnit`  | Support business-unit cost reporting            |

## 5. Pending Team Decisions

1. **Reporting timezone:** Which timezone and reporting calendar should billing and telemetry use?
2. **Cost allocation:** How should direct and shared cloud costs be allocated to applications? Which costs should be included?
3. **Telemetry:** Which sources will provide Daily Active Users and API-call counts, and how will they map to applications?
