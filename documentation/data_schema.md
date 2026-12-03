# FinOpsFlow Data Schema

> **Status:** Initial proposed schema for review

The table below contains the 44 billing columns from the supplied schema, in source order. Proposed types and descriptions follow the source schema.

| Column Name | Proposed Type | Description |
|---|---|---|
| `AvailabilityZone` | String | Availability zone associated with the billed resource or usage. |
| `BilledCost` | Decimal | Cost amount billed for the charge. |
| `BillingAccountId` | String | Identifier of the billing account. |
| `BillingAccountName` | String | Display name of the billing account. |
| `BillingCurrency` | String | Currency code used for the billed amount. |
| `BillingPeriodEnd` | Timestamp | End boundary of the billing period. |
| `BillingPeriodStart` | Timestamp | Start boundary of the billing period. |
| `ChargeCategory` | String | Category that classifies the charge. |
| `ChargeClass` | String | Classification of the charge within its category. |
| `ChargeDescription` | String | Description supplied for the charge. |
| `ChargeFrequency` | String | Frequency at which the charge is billed. |
| `ChargePeriodEnd` | Timestamp | End boundary of the period covered by the charge. |
| `ChargePeriodStart` | Timestamp | Start boundary of the period covered by the charge. |
| `CommitmentDiscountCategory` | String | Category of the associated commitment discount. |
| `CommitmentDiscountId` | String | Identifier of the commitment discount. |
| `CommitmentDiscountName` | String | Name of the commitment discount. |
| `CommitmentDiscountStatus` | String | Status of the commitment discount. |
| `CommitmentDiscountType` | String | Type of commitment discount. |
| `ConsumedQuantity` | Decimal | Quantity of the resource or service consumed. |
| `ConsumedUnit` | String | Unit used to measure consumed quantity. |
| `ContractedCost` | Decimal | Cost calculated using contracted pricing. |
| `ContractedUnitPrice` | Decimal | Contracted price per pricing unit. |
| `EffectiveCost` | Decimal | Effective cost attributed to the charge. |
| `InvoiceIssuerName` | String | Name of the entity issuing the invoice. |
| `ListCost` | Decimal | Cost calculated using list pricing. |
| `ListUnitPrice` | Decimal | List price per pricing unit. |
| `PricingCategory` | String | Category describing the applied pricing. |
| `PricingQuantity` | Decimal | Quantity used to calculate the charge. |
| `PricingUnit` | String | Unit used for the pricing quantity or unit price. |
| `ProviderName` | String | Name of the cloud or service provider. |
| `PublisherName` | String | Name of the publisher associated with the service or SKU. |
| `RegionId` | String | Identifier of the region. |
| `RegionName` | String | Display name of the region. |
| `ResourceId` | String | Identifier of the billed resource. |
| `ResourceName` | String | Display name of the billed resource. |
| `ResourceType` | String | Type of the billed resource. |
| `ServiceCategory` | String | Category of the billed service. |
| `Id` | String | Identifier for this record or charge. |
| `ServiceName` | String | Name of the billed service. |
| `SkuId` | String | Identifier of the SKU. |
| `SkuPriceId` | String | Identifier of the SKU price record. |
| `SubAccountId` | String | Identifier of the associated sub-account. |
| `SubAccountName` | String | Display name of the associated sub-account. |
| `Tags` | `Map<String, String>` | Resource tags represented as key-value pairs. |

## Changing the schema

Suggest changes through a PR from a feature branch. Ask affected module owners to review it before merging.