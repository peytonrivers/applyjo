"""Legacy independent-deadline suite retired; use guarded Stripe lifecycle tests."""
if __name__ == "__main__":
    from run_payment_regressions import run_guarded
    run_guarded("test_checkout_expiration.py")
