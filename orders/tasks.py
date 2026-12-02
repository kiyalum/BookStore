import csv
import os
from datetime import timedelta
from decimal import Decimal
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from .models import Order


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_order_confirmation_email_task(self, order_id: int):
    """Asynchronously sending an email after successful payment of the order."""
    try:
        order = Order.objects.get(id=order_id)
        send_mail(
            subject=f'Order #{order.id} Successful',
            message=(
                f'Hi {order.first_name},\n\n'
                f'Thank you for your purchase! Your order ID is {order.id}.\n'
                f'Total paid: {order.get_total_cost()} UAH.'
            ),
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@store.com'),
            recipient_list=[order.email],
            fail_silently=False,
        )
        return f"Email sent for Order #{order_id}"
    except Order.DoesNotExist:
        return f"Order #{order_id} does not exist"
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task
def generate_daily_sales_report_task():
    """Generate a CSV report of paid orders for the last 24 hours."""
    now = timezone.now()
    since = now - timedelta(days=1)
    paid_orders = (
        Order.objects.filter(paid=True, updated_at__gte=since)
        .prefetch_related('items__book')
    )

    reports_dir = os.path.join(settings.BASE_DIR, 'reports')
    os.makedirs(reports_dir, exist_ok=True)
    filename = f"sales_report_{now.strftime('%Y_%m_%d')}.csv"
    filepath = os.path.join(reports_dir, filename)

    total_revenue = Decimal('0.00')
    orders_count = 0

    with open(filepath, mode='w', newline='', encoding='utf-8') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(['Order ID', 'Customer Email', 'Status', 'Total Cost (UAH)', 'Created At'])

        for order in paid_orders:
            cost = order.get_total_cost()
            total_revenue += cost
            orders_count += 1
            writer.writerow([
                order.id,
                order.email,
                order.status,
                f"{cost:.2f}",
                order.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            ])

        writer.writerow([])
        writer.writerow(['TOTAL ORDERS', orders_count, 'TOTAL REVENUE (UAH)', f"{total_revenue:.2f}"])

    return f"Generated {filename}: {orders_count} orders, {total_revenue} UAH"
