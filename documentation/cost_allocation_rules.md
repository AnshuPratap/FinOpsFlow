# Cost Allocation Rules

> **Status:** Proposed allocation guidance for team review. The example split is illustrative and is not an approved rule for real billing records.

## Why we allocate costs

Billing data tells us what a cloud resource cost. It may not show which application benefited from that resource. Before we calculate cost per active user or cost per API call, we need to assign the relevant cost to an application using an agreed rule.

## Direct allocation

When a resource clearly belongs to one application, assign its eligible cost directly to that application. Use the agreed cost measure, reporting date, and billing currency. The billing source provides `ResourceId` (Analytics field `resource_id`) and `Tags` (Analytics field `tags_json`) as possible mapping evidence. These fields do not by themselves establish an ApplicationId; use only a verified, approved resource or tag mapping.

## Shared allocation

When a resource supports more than one application, divide its cost using a rule the team has agreed on. Keep a record of the rule and supporting information so the allocation can be explained later.

### Example

A shared resource costs ₹1,000 and supports two applications. For illustration, assume the agreed example split is 60% for App A and 40% for App B:

| Application | Allocation share | Allocated cost |
|---|---:|---:|
| App A | 60% | ₹600 |
| App B | 40% | ₹400 |
| **Total** | **100%** | **₹1,000** |

This example shows the arithmetic only. Do not use the 60/40 split for real billing records unless the team approves it and confirms the supporting allocation data.

## When allocation information is missing

If we cannot identify which application owns a cost, or there is no approved rule for splitting a shared cost, mark the cost as **unallocated**. Don’t guess an application or silently leave the cost out. Report unallocated costs separately until an approved mapping or rule is available.

## Before using allocations in metrics

Apply allocation before dividing by active users or API calls. Keep amounts in their billing currency; do not combine currencies unless the team approves a conversion method.

The team still needs to agree which costs to include, how to identify direct ownership, which rule to use for each type of shared resource, and how to maintain allocation mappings when ownership changes.