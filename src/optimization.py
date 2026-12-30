"""Transparent replenishment heuristic, not a guaranteed cost optimum."""
import math

def reorder_policy(forecast, residual_sd, lead_days, available, in_transit=0, buffer=1.65, review_days=1):
    if min(forecast,residual_sd,available,in_transit,buffer,review_days)<0 or lead_days<1:
        raise ValueError("Inputs must be non-negative and lead time at least one day")
    safety=math.ceil(buffer*residual_sd*math.sqrt(lead_days))
    reorder=math.ceil(forecast*lead_days)+safety
    target=math.ceil(forecast*(lead_days+review_days))+safety
    position=available+in_transit
    return {"safety_stock":safety,"reorder_point":reorder,"target_stock":target,
            "inventory_position":position,"suggested_order":max(0,target-position) if position<=reorder else 0}
