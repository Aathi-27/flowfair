"""Settlement rules. Pure functions so the money path is testable in isolation."""


def charge_for_ml(delivered_ml: int, rate_paise_per_litre: int) -> int:
    """Paise owed for the litres the meter actually counted, rounded half-up."""
    if delivered_ml <= 0 or rate_paise_per_litre <= 0:
        return 0
    return (delivered_ml * rate_paise_per_litre + 500) // 1000


def hold_for_litres(litres: int, rate_paise_per_litre: int) -> int:
    """Credit reserved up front for a booking of `litres`."""
    if litres <= 0:
        return 0
    return litres * rate_paise_per_litre


def settle_amounts(delivered_ml: int, rate_paise_per_litre: int, hold_paise: int) -> tuple[int, int]:
    """Return (charged_paise, refunded_paise). A charge can never exceed the hold."""
    charged = min(charge_for_ml(delivered_ml, rate_paise_per_litre), hold_paise)
    charged = max(charged, 0)
    return charged, hold_paise - charged


def litres(delivered_ml: int) -> float:
    return round(delivered_ml / 1000.0, 2)
