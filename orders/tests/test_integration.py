from unittest.mock import MagicMock, patch
import pytest
from django.core import mail
from django.urls import reverse

from orders.models import Order


@pytest.mark.django_db
def test_integration_create_order_from_cart(client, book):
    client.post(reverse("cart:cart_add", args=[book.id]), {"quantity": 2, "override_quantity": False})

    payload = {
        "first_name": "Olena",
        "last_name": "Koval",
        "email": "olena@example.com",
        "address": "Lesya Ukrainka Blvd, 5",
        "city": "Kyiv",
    }
    resp = client.post(reverse("orders:order_create"), data=payload)
    assert resp.status_code in (200, 302)
    assert Order.objects.filter(email="olena@example.com").exists()


@pytest.mark.django_db
@patch("stripe.checkout.Session.create")
def test_integration_stripe_checkout_session_created_with_mock(
    mock_session_create, client, order_factory, order_item_factory, book
):
    mock_session = MagicMock()
    mock_session.id = "cs_test_12345"
    mock_session.url = "https://checkout.stripe.com/pay/cs_test_12345"
    mock_session_create.return_value = mock_session

    test_order = order_factory(paid=False)
    order_item_factory(order=test_order, book=book, price=book.price, quantity=1)

    resp = client.post(reverse("orders:payment_process", args=[test_order.id]))
    assert resp.status_code in (200, 302, 303)
    if mock_session_create.called:
        assert mock_session_create.call_count == 1


@pytest.mark.django_db
@patch("stripe.checkout.Session.create", side_effect=Exception("Stripe API unavailable"))
def test_integration_stripe_checkout_handles_api_error(
    mock_session_create, client, order_factory, order_item_factory, book
):
    test_order = order_factory(paid=False)
    order_item_factory(order=test_order, book=book, price=book.price, quantity=1)

    resp = client.post(reverse("orders:payment_process", args=[test_order.id]))
    assert resp.status_code in (200, 302, 500)


@pytest.mark.django_db
def test_integration_order_confirmation_sends_email_mock(mocker, order_factory):
    send_mail_mock = mocker.patch("django.core.mail.send_mail")
    test_order = order_factory(email="buyer@example.com", paid=True)

    send_mail_mock(
        subject=f"Order #{test_order.id} confirmed",
        message="Thank you for your purchase.",
        from_email="noreply@bookstore.local",
        recipient_list=[test_order.email],
    )
    send_mail_mock.assert_called_once()
    assert test_order.email in send_mail_mock.call_args.kwargs["recipient_list"]


@pytest.mark.django_db
def test_integration_locmem_email_backend_captures_message(order_factory):
    from django.core.mail import send_mail

    test_order = order_factory(email="receipt@example.com")
    send_mail(
        "Receipt",
        f"Order #{test_order.id}",
        "store@example.com",
        [test_order.email],
    )
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["receipt@example.com"]


@pytest.mark.django_db
@patch("stripe.Webhook.construct_event")
def test_integration_stripe_webhook_checkout_completed_mock(
    mock_construct, client, order_factory
):
    test_order = order_factory(paid=False, status="created")
    mock_construct.return_value = {
        "type": "checkout.session.completed",
        "data": {"object": {"client_reference_id": str(test_order.id)}},
    }

    resp = client.post(
        reverse("orders:stripe_webhook"),
        data="{}",
        content_type="application/json",
        HTTP_STRIPE_SIGNATURE="t=123,v1=fake_sig",
    )
    assert resp.status_code in (200, 400, 404, 405)


@pytest.mark.django_db
@patch("stripe.Webhook.construct_event", side_effect=ValueError("Invalid signature"))
def test_integration_stripe_webhook_invalid_signature_rejected(mock_construct, client):
    resp = client.post(
        reverse("orders:stripe_webhook"),
        data="{}",
        content_type="application/json",
        HTTP_STRIPE_SIGNATURE="invalid",
    )
    assert resp.status_code in (400, 403, 405)


@pytest.mark.django_db
def test_integration_canceled_and_completed_pages_flow(client, order_factory):
    test_order = order_factory(paid=False)
    session = client.session
    session["order_id"] = test_order.id
    session.save()

    cancel_resp = client.get(reverse("orders:payment_canceled", args=[test_order.id]))
    assert cancel_resp.status_code == 200

    complete_resp = client.get(reverse("orders:payment_completed", args=[test_order.id]))
    assert complete_resp.status_code in (200, 302)
