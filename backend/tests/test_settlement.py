from app.settlement import charge_for_ml, hold_for_litres, settle_amounts


def test_charge_is_per_litre_delivered():
    assert charge_for_ml(1000, 45) == 45
    assert charge_for_ml(21_000, 45) == 945
    assert charge_for_ml(0, 45) == 0


def test_charge_rounds_half_up_to_the_paisa():
    # 1.234 L at Rs 0.45/L = 55.53 paise -> 56 paise
    assert charge_for_ml(1234, 45) == 56


def test_hold_is_the_authorised_amount():
    assert hold_for_litres(100, 45) == 4500


def test_a_charge_never_exceeds_the_hold():
    charged, refunded = settle_amounts(500_000, 45, 4500)
    assert charged == 4500
    assert refunded == 0


def test_partial_delivery_refunds_the_rest():
    charged, refunded = settle_amounts(21_000, 45, 4500)
    assert charged == 945
    assert refunded == 3555


def test_nothing_delivered_costs_nothing():
    charged, refunded = settle_amounts(0, 45, 4500)
    assert charged == 0
    assert refunded == 4500
