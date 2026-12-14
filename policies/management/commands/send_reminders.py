from datetime import timedelta
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from policies.models import Policy, PolicyRenewal

class Command(BaseCommand):
    help = "Send reminders on selected days before policy premium payments and renewals."

    def add_arguments(self, parser):
        parser.add_argument("--days", default="30,7,1,0", help="Comma-separated reminder lead times; default: 30,7,1,0")

    def handle(self, *args, **options):
        try:
            lead_days = sorted({int(value.strip()) for value in options["days"].split(",") if value.strip()})
            if any(day < 0 for day in lead_days):
                raise ValueError
        except ValueError as exc:
            raise CommandError("--days must be comma-separated non-negative integers") from exc
        today = timezone.localdate()
        target_dates = [today + timedelta(days=day) for day in lead_days]
        sent = 0
        policies = Policy.objects.filter(status="active", next_due_date__in=target_dates).select_related("customer")
        for policy in policies:
            if not policy.customer.email:
                continue
            days_left = (policy.next_due_date - today).days
            send_mail(
                "Premium payment due",
                f"Premium for policy {policy.policy_number} is due on {policy.next_due_date} ({days_left} day(s)).",
                None, [policy.customer.email], fail_silently=False,
            )
            sent += 1
        renewals = PolicyRenewal.objects.filter(is_renewed=False, renewal_date__in=target_dates).select_related("policy__customer")
        for renewal in renewals:
            customer = renewal.policy.customer
            if not customer.email:
                continue
            days_left = (renewal.renewal_date - today).days
            send_mail(
                "Policy renewal due",
                f"Policy {renewal.policy.policy_number} is due for renewal on {renewal.renewal_date} ({days_left} day(s)).",
                None, [customer.email], fail_silently=False,
            )
            sent += 1
        self.stdout.write(self.style.SUCCESS(f"Sent {sent} reminder email(s)."))
