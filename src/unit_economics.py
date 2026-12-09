"""Small Unit Economics prototype using caller-supplied billing, allocation, and telemetry rows.

The module intentionally does not read Parquet or choose a reporting timezone.
Callers provide usage_date after applying the agreed reporting calendar.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, localcontext
from typing import Any

Record = Mapping[str, Any]
ResourceKey = tuple[str, str, str]


class UnitEconomicsInputError(ValueError):
    """Raised when required Unit Economics inputs are invalid or ambiguous."""


def _field(row: Record, *names: str) -> Any:
    for name in names:
        if name in row:
            return row[name]
    return None


def _text(value: Any) -> str | None:
    if value is None:
        return None
    result = str(value).strip()
    return result or None


def _required_text(row: Record, label: str, *names: str) -> str:
    value = _text(_field(row, *names))
    if value is None:
        raise UnitEconomicsInputError(f"Missing required value: {label}")
    return value


def _parse_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not value.strip():
        raise UnitEconomicsInputError("usage_date is required")
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise UnitEconomicsInputError(
            f"Invalid usage_date: {value!r}; expected YYYY-MM-DD"
        ) from exc


def _decimal(value: Any, label: str, *, allow_missing: bool = False) -> Decimal | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        if allow_missing:
            return None
        raise UnitEconomicsInputError(f"Missing required value: {label}")
    if isinstance(value, bool) or isinstance(value, float):
        raise UnitEconomicsInputError(
            f"{label} must be exact text, integer, or Decimal; floating point is not accepted"
        )
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise UnitEconomicsInputError(f"Invalid decimal for {label}: {value!r}") from exc
    if not result.is_finite():
        raise UnitEconomicsInputError(f"{label} must be finite")
    return result


def _count(value: Any, label: str) -> int | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, bool):
        raise UnitEconomicsInputError(f"{label} must be a non-negative integer")
    try:
        if isinstance(value, int):
            result = value
        elif isinstance(value, str):
            token = value.strip()
            if not token.isascii() or not token.lstrip("+").isdigit():
                raise ValueError
            result = int(token)
        else:
            raise ValueError
    except ValueError as exc:
        raise UnitEconomicsInputError(
            f"{label} must be a non-negative integer"
        ) from exc
    if result < 0:
        raise UnitEconomicsInputError(f"{label} must be non-negative")
    return result


def _resource_key(row: Record) -> tuple[ResourceKey | None, str | None]:
    provider = _text(_field(row, "provider_name", "ProviderName"))
    account = _text(_field(row, "billing_account_id", "BillingAccountId"))
    resource = _text(_field(row, "resource_id", "ResourceId"))
    if resource is None:
        return None, "missing_resource_id"
    if provider is None:
        return None, "missing_provider_name"
    if account is None:
        return None, "missing_billing_account_id"
    return (provider.upper(), account, resource), None


def _build_allocations(
    allocation_rows: Iterable[Record],
) -> dict[ResourceKey, tuple[tuple[str, Decimal], ...]]:
    grouped: dict[ResourceKey, list[tuple[str, Decimal]]] = {}
    seen: set[tuple[ResourceKey, str]] = set()

    for row in allocation_rows:
        key, reason = _resource_key(row)
        if key is None:
            raise UnitEconomicsInputError(
                f"Allocation row has an incomplete resource key: {reason}"
            )
        app_id = _required_text(row, "application_id", "application_id", "ApplicationId")
        weight = _decimal(
            _field(row, "allocation_weight", "AllocationWeight"),
            "allocation_weight",
        )
        assert weight is not None
        if weight <= 0 or weight > 1:
            raise UnitEconomicsInputError(
                "allocation_weight must be greater than 0 and at most 1"
            )
        pair = (key, app_id)
        if pair in seen:
            raise UnitEconomicsInputError(
                f"Duplicate allocation mapping for resource and application: {app_id}"
            )
        seen.add(pair)
        grouped.setdefault(key, []).append((app_id, weight))

    result = {}
    for key, entries in grouped.items():
        total = sum((weight for _, weight in entries), Decimal("0"))
        if total != Decimal("1"):
            raise UnitEconomicsInputError(
                f"Allocation weights for resource {key[2]!r} must sum to 1; got {total}"
            )
        result[key] = tuple(sorted(entries, key=lambda item: item[0]))
    return result


def _unit_cost(cost: Decimal, denominator: int | None, status: str) -> tuple[Decimal | None, str]:
    if status == "missing_telemetry":
        return None, status
    if denominator is None:
        return None, "missing_value"
    if denominator == 0:
        return None, "zero_denominator"
    with localcontext() as context:
        context.prec = 50
        return cost / Decimal(denominator), "calculated"


def calculate_unit_economics(
    billing_rows: Iterable[Record],
    allocation_rows: Iterable[Record],
    telemetry_rows: Iterable[Record],
) -> dict[str, list[dict[str, Any]]]:
    """Allocate resource costs, then calculate daily per-user and per-call costs.

    Billing rows use Analytics staging names (or source-name aliases) plus a
    caller-derived usage_date. Allocation weights are exact Decimal-compatible
    values and must total 1 for each provider/account/resource. Telemetry must
    contain at most one row per usage_date and application_id.
    """
    allocations = _build_allocations(allocation_rows)
    telemetry: dict[tuple[date, str], dict[str, Any]] = {}

    for row in telemetry_rows:
        day = _parse_date(_field(row, "usage_date", "UsageDate"))
        app_id = _required_text(row, "application_id", "application_id", "ApplicationId")
        key = (day, app_id)
        if key in telemetry:
            raise UnitEconomicsInputError(
                f"Duplicate telemetry row for {day.isoformat()} and application {app_id}"
            )
        telemetry[key] = {
            "business_unit": _text(_field(row, "business_unit", "BusinessUnit")),
            "active_users": _count(
                _field(row, "active_users", "ActiveUsers"), "active_users"
            ),
            "api_calls": _count(_field(row, "api_calls", "ApiCalls"), "api_calls"),
        }

    allocated: dict[tuple[date, str, str], Decimal] = {}
    unallocated: list[dict[str, Any]] = []
    for row in billing_rows:
        day = _parse_date(_field(row, "usage_date", "UsageDate"))
        currency = _required_text(row, "billing_currency", "billing_currency", "BillingCurrency")
        cost = _decimal(
            _field(row, "effective_cost", "EffectiveCost"), "effective_cost"
        )
        assert cost is not None
        resource_key, key_issue = _resource_key(row)
        weights = allocations.get(resource_key) if resource_key is not None else None

        if key_issue is not None or not weights:
            provenance = _field(
                row, "logical_csv_record_ordinal", "logical_record_ordinal"
            )
            unallocated_row = {
                "usage_date": day.isoformat(),
                "billing_currency": currency,
                "provider_name": _text(_field(row, "provider_name", "ProviderName")),
                "billing_account_id": _text(
                    _field(row, "billing_account_id", "BillingAccountId")
                ),
                "resource_id": _text(_field(row, "resource_id", "ResourceId")),
                "effective_cost": cost,
                "reason": key_issue or "missing_allocation",
            }
            if provenance is not None:
                unallocated_row["logical_csv_record_ordinal"] = provenance
            unallocated.append(unallocated_row)
            continue

        with localcontext() as context:
            context.prec = 50
            for app_id, weight in weights:
                metric_key = (day, app_id, currency)
                allocated[metric_key] = allocated.get(metric_key, Decimal("0")) + (
                    cost * weight
                )

    metrics: list[dict[str, Any]] = []
    for day, app_id, currency in sorted(
        allocated, key=lambda item: (item[0], item[1], item[2])
    ):
        cost = allocated[(day, app_id, currency)]
        usage = telemetry.get((day, app_id))
        if usage is None:
            active_users = api_calls = None
            business_unit = None
            telemetry_state = "missing_telemetry"
        else:
            active_users = usage["active_users"]
            api_calls = usage["api_calls"]
            business_unit = usage["business_unit"]
            telemetry_state = "present"

        user_cost, user_status = _unit_cost(cost, active_users, telemetry_state)
        call_cost, call_status = _unit_cost(cost, api_calls, telemetry_state)

        previous_day = day - timedelta(days=1)
        previous_key = (previous_day, app_id, currency)
        if previous_key not in allocated:
            daily_change = None
            change_status = "previous_day_missing"
        else:
            previous_cost = allocated[previous_key]
            if previous_cost == 0:
                daily_change = None
                change_status = "previous_day_cost_zero"
            else:
                with localcontext() as context:
                    context.prec = 50
                    daily_change = (
                        (cost - previous_cost) / previous_cost * Decimal("100")
                    )
                change_status = "calculated"

        metrics.append({
            "usage_date": day.isoformat(),
            "application_id": app_id,
            "business_unit": business_unit,
            "billing_currency": currency,
            "allocated_cost": cost,
            "active_users": active_users,
            "api_calls": api_calls,
            "cost_per_active_user": user_cost,
            "cost_per_active_user_status": user_status,
            "cost_per_api_call": call_cost,
            "cost_per_api_call_status": call_status,
            "daily_cloud_cost_change_pct": daily_change,
            "daily_cloud_cost_change_status": change_status,
        })

    allocated_app_days = {(day, app) for day, app, _ in allocated}
    unmatched_telemetry = []
    for (day, app_id), usage in sorted(telemetry.items()):
        if (day, app_id) not in allocated_app_days:
            unmatched_telemetry.append({
                "usage_date": day.isoformat(),
                "application_id": app_id,
                "business_unit": usage["business_unit"],
                "reason": "missing_allocated_cost",
            })

    return {
        "metrics": metrics,
        "unallocated_costs": unallocated,
        "unmatched_telemetry": unmatched_telemetry,
    }