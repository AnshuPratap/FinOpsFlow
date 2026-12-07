# Telemetry Input Schema

## Why we need this data

Cloud billing shows how much the application costs. Telemetry shows how people use it. We need both to work out measures such as cost per active user and cost per API call.

This is a proposed input format for the Unit Economics module. The sample values are for illustration only; they do not represent real FinOpsFlow telemetry.

## Fields we propose

| Field | Type | Example | In simple terms |
|---|---|---|---|
| `UsageDate` | `DATE` | `2026-12-05` | The date the activity took place. |
| `ApplicationId` | `VARCHAR` | `APP001` | Which application the activity belongs to. |
| `BusinessUnit` | `VARCHAR` | `Payments` | The business area associated with the application. |
| `ActiveUsers` | `BIGINT` | `100` | How many active users the application had that day. |
| `ApiCalls` | `BIGINT` | `50000` | How many API calls the application received that day. |

## Example

The companion file `data/sample_telemetry.csv` has one example row:

```csv
UsageDate,ApplicationId,BusinessUnit,ActiveUsers,ApiCalls
2026-12-05,APP001,Payments,100,50000
```

This row shows one application, one business unit, and its user and API activity for one date. It is sample data for illustrating the format, not a real data extract.

## Things to agree on

Before using real telemetry, the team still needs to confirm where the data will come from, which timezone defines `UsageDate`, and how application IDs will match billing and cost-allocation records. If a count is missing, keep it marked as missing; do not treat it as zero.