
from copy import deepcopy

from unittest.mock import Mock, patch

import stripe

from stripe_webhook_worker import (

    verify_underlying_payment,

    ReconciliationError

)


# ============================================================
# TEST FIXTURES
# ============================================================

ownership = {

    "subscription": {

        "id": "sub_test",

        "customer": "cus_test"

    }

}


invoice = {

    "id": "in_test"

}


verified_invoice = {

    "amount_cents": 1999,

    "currency": "usd"

}


invoice_payments = {

    "has_more": False,

    "data": [

        {

            "id": "inpay_test",

            "livemode": False,

            "invoice": "in_test",

            "status": "paid",

            "amount_paid": 1999,

            "currency": "usd",

            "payment": {

                "type": "payment_intent",

                "payment_intent": "pi_test"

            }

        }

    ]

}


payment_intent = {

    "id": "pi_test",

    "livemode": False,

    "status": "succeeded",

    "customer": "cus_test",

    "currency": "usd",

    "amount": 1999,

    "amount_received": 1999,

    "latest_charge": "ch_test"

}


charge = {

    "id": "ch_test",

    "livemode": False,

    "payment_intent": "pi_test",

    "customer": "cus_test",

    "status": "succeeded",

    "paid": True,

    "captured": True,

    "currency": "usd",

    "amount": 1999,

    "amount_captured": 1999,

    "refunded": False,

    "amount_refunded": 0,

    "disputed": False

}


# ============================================================
# SIMULATED STRIPE REQUESTS
# ============================================================

def verify(fixtures):

    payments_data, intent_data, charge_data = fixtures

    def mock_stripe_api_call(function, *args, **kwargs):

        result = Mock()

        if function == stripe.InvoicePayment.list:

            assert kwargs["invoice"] == "in_test"

            result.to_dict.return_value = payments_data

        elif function == stripe.PaymentIntent.retrieve:

            assert args == ("pi_test",)

            result.to_dict.return_value = intent_data

        elif function == stripe.Charge.retrieve:

            assert args == ("ch_test",)

            result.to_dict.return_value = charge_data

        else:

            raise AssertionError(
                "Unexpected Stripe request"
            )

        return result


    with patch(

        "stripe_webhook_worker.validate_worker_environment"

    ), patch(

        "stripe_webhook_worker.verify_paid_invoice",

        return_value=verified_invoice

    ), patch(

        "stripe_webhook_worker.stripe_api_call",

        side_effect=mock_stripe_api_call

    ):

        return verify_underlying_payment(

            invoice=invoice,

            ownership=ownership

        )


def make_fixtures():

    return deepcopy([

        invoice_payments,

        payment_intent,

        charge

    ])


def assert_rejected(label, mutate):

    fixtures = make_fixtures()

    mutate(fixtures)

    try:

        verify(fixtures)

    except ReconciliationError:

        print(f"PASS: {label}")

    else:

        raise AssertionError(
            f"Invalid transaction accepted: {label}"
        )


# ============================================================
# RUN TESTS
# ============================================================

def run_tests():

    result = verify(make_fixtures())

    assert result["stripe_invoice_payment_id"] == "inpay_test"

    assert result["stripe_payment_intent_id"] == "pi_test"

    assert result["stripe_charge_id"] == "ch_test"

    assert result["amount_cents"] == 1999

    print("PASS: Valid Stripe transaction accepted")


    assert_rejected(

        "Missing invoice payment rejected",

        lambda f: f[0].update(data=[])

    )


    assert_rejected(

        "Multiple paid invoice payments rejected",

        lambda f: f[0]["data"].append(

            deepcopy(f[0]["data"][0])

        )

    )


    assert_rejected(

        "Incorrect invoice ownership rejected",

        lambda f: f[0]["data"][0].update(

            invoice="in_wrong"

        )

    )


    assert_rejected(

        "Incorrect invoice payment amount rejected",

        lambda f: f[0]["data"][0].update(

            amount_paid=100

        )

    )


    assert_rejected(

        "Unsupported payment type rejected",

        lambda f: f[0]["data"][0]["payment"].update(

            type="payment_record"

        )

    )


    assert_rejected(

        "Unsuccessful PaymentIntent rejected",

        lambda f: f[1].update(

            status="requires_payment_method"

        )

    )


    assert_rejected(

        "Incorrect PaymentIntent customer rejected",

        lambda f: f[1].update(

            customer="cus_wrong"

        )

    )


    assert_rejected(

        "Incorrect received amount rejected",

        lambda f: f[1].update(

            amount_received=100

        )

    )


    assert_rejected(

        "Uncaptured charge rejected",

        lambda f: f[2].update(

            captured=False

        )

    )


    assert_rejected(

        "Incorrect captured amount rejected",

        lambda f: f[2].update(

            amount_captured=100

        )

    )


    assert_rejected(

        "Incorrect charge ownership rejected",

        lambda f: f[2].update(

            payment_intent="pi_wrong"

        )

    )


    assert_rejected(

        "Fully refunded charge rejected",

        lambda f: f[2].update(

            refunded=True,

            amount_refunded=1999

        )

    )


    assert_rejected(

        "Partially refunded charge rejected",

        lambda f: f[2].update(

            amount_refunded=500

        )

    )


    assert_rejected(

        "Disputed charge rejected",

        lambda f: f[2].update(

            disputed=True

        )

    )


    assert_rejected(

        "Live PaymentIntent rejected",

        lambda f: f[1].update(

            livemode=True

        )

    )


    assert_rejected(

        "Live charge rejected",

        lambda f: f[2].update(

            livemode=True

        )

    )


    assert_rejected(

        "Incorrect payment currency rejected",

        lambda f: f[2].update(

            currency="eur"

        )

    )


    assert_rejected(

        "Live invoice payment rejected",

        lambda f: f[0]["data"][0].update(

            livemode=True

        )

    )


    assert_rejected(

        "Unexpected payment pagination rejected",

        lambda f: f[0].update(

            has_more=True

        )

    )


    print(

        "\nALL 20 UNDERLYING PAYMENT "
        "VERIFICATION TESTS PASSED"

    )


if __name__ == "__main__":

    run_tests()
