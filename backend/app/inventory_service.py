import math


def recommend_inventory(
    forecast,
    stock_on_hand,
    lead_time_days,
    review_period_days,
    buffer_days
):

    days_required = (
        lead_time_days + review_period_days + buffer_days
    )

    if days_required > len(forecast):
        raise ValueError("Planning period exceeds forecast horizon")

    predictions = [
        float(item["predicted_units"])
        for item in forecast
    ]

    lead_demand = math.ceil(
        sum(predictions[:lead_time_days])
    )

    reorder_point = math.ceil(
        sum(predictions[:lead_time_days + buffer_days])
    )

    safety_buffer = reorder_point - lead_demand

    target_stock = math.ceil(
        sum(predictions[:days_required])
    )

    if stock_on_hand < lead_demand:
        status = "STOCKOUT RISK"

    elif stock_on_hand <= reorder_point:
        status = "REORDER REQUIRED"

    elif stock_on_hand > target_stock:
        status = "OVERSTOCK"

    else:
        status = "HEALTHY"

    order_quantity = (
        max(0, target_stock - stock_on_hand)
        if stock_on_hand <= reorder_point
        else 0
    )

    return {
        "status": status,
        "current_stock": stock_on_hand,
        "lead_time_days": lead_time_days,
        "review_period_days": review_period_days,
        "buffer_days": buffer_days,
        "lead_time_demand": lead_demand,
        "safety_buffer": safety_buffer,
        "reorder_point": reorder_point,
        "target_stock": target_stock,
        "recommended_order_quantity": order_quantity
    }
