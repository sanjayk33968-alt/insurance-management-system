from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from policies.models import (
    Agent,
    Claim,
    InsuranceCompany,
    InsuranceProduct,
    Policy,
    PolicyHolder,
    PolicyRenewal,
    PremiumPayment,
)


User = get_user_model()


def demo_user(username, password, first_name, last_name, email, *, staff=False, superuser=False):
    user, _ = User.objects.get_or_create(username=username)
    user.first_name = first_name
    user.last_name = last_name
    user.email = email
    user.is_active = True
    user.is_staff = staff
    user.is_superuser = superuser
    user.set_password(password)
    user.save()
    return user


class Command(BaseCommand):
    help = "Create synthetic sample records and local demonstration accounts."

    def handle(self, *args, **options):
        today = date.today()
        customer = demo_user("demo_customer", "CustomerDemo123!", "Aarav", "Mehta", "customer@example.local")
        customer2 = demo_user("demo_customer2", "CustomerDemo123!", "Mira", "Shah", "customer2@example.local")
        agent_user = demo_user("demo_agent", "AgentDemo123!", "Rohan", "Kapoor", "agent@example.local")
        agent_user2 = demo_user("demo_agent2", "AgentDemo123!", "Anaya", "Rao", "agent2@example.local")
        demo_user(
            "demo_manager", "ManagerDemo123!", "Demo", "Manager", "manager@example.local",
            staff=True, superuser=True,
        )

        company, _ = InsuranceCompany.objects.get_or_create(
            code="DEMO",
            defaults={
                "name": "Northstar Assurance",
                "address": "100 Sample Avenue, Bengaluru",
                "phone": "0800000000",
                "email": "hello@example.local",
                "website": "https://example.com",
            },
        )
        agent, _ = Agent.objects.get_or_create(
            user=agent_user,
            defaults={
                "agent_code": "AG-DEMO-001",
                "company": company,
                "phone": "0800000001",
                "address": "Bengaluru",
                "license_number": "DEMO-LIC-001",
                "license_expiry": today + timedelta(days=365),
                "commission_rate": Decimal("5.00"),
            },
        )
        agent2, _ = Agent.objects.get_or_create(
            user=agent_user2,
            defaults={
                "agent_code": "AG-DEMO-002",
                "company": company,
                "phone": "0800000002",
                "address": "Mysuru",
                "license_number": "DEMO-LIC-002",
                "license_expiry": today + timedelta(days=520),
                "commission_rate": Decimal("7.50"),
            },
        )

        health, _ = InsuranceProduct.objects.get_or_create(
            company=company,
            name="Northstar Health Plus",
            defaults={
                "type": "health", "description": "Synthetic individual health cover.",
                "min_amount": 10000, "max_amount": 1000000, "premium_rate": Decimal("2.50"),
            },
        )
        auto, _ = InsuranceProduct.objects.get_or_create(
            company=company,
            name="Northstar Motor Secure",
            defaults={
                "type": "auto", "description": "Synthetic comprehensive motor cover.",
                "min_amount": 50000, "max_amount": 3000000, "premium_rate": Decimal("3.20"),
            },
        )

        policy1, _ = Policy.objects.get_or_create(
            policy_number="POL-DEMO-001",
            defaults={
                "policy_type": "health", "customer": customer, "company": company, "agent": agent_user,
                "start_date": today - timedelta(days=30), "end_date": today + timedelta(days=335),
                "premium_amount": Decimal("12500.00"), "sum_insured": Decimal("500000.00"),
                "status": "active", "payment_frequency": "yearly", "next_due_date": today + timedelta(days=20),
            },
        )
        policy2, _ = Policy.objects.get_or_create(
            policy_number="POL-DEMO-002",
            defaults={
                "policy_type": "auto", "customer": customer2, "company": company, "agent": agent_user2,
                "start_date": today - timedelta(days=100), "end_date": today + timedelta(days=265),
                "premium_amount": Decimal("18400.00"), "sum_insured": Decimal("850000.00"),
                "status": "active", "payment_frequency": "yearly", "next_due_date": today + timedelta(days=7),
            },
        )

        PolicyHolder.objects.get_or_create(
            user=customer,
            defaults={
                "policy": policy1, "first_name": "Aarav", "last_name": "Mehta", "date_of_birth": date(2000, 5, 14),
                "gender": "M", "phone": "9000000001", "email": customer.email, "address": "Bengaluru",
                "occupation": "Student", "annual_income": Decimal("450000.00"),
            },
        )
        PolicyHolder.objects.get_or_create(
            user=customer2,
            defaults={
                "policy": policy2, "first_name": "Mira", "last_name": "Shah", "date_of_birth": date(1998, 9, 22),
                "gender": "F", "phone": "9000000002", "email": customer2.email, "address": "Mysuru",
                "occupation": "Designer", "annual_income": Decimal("720000.00"),
            },
        )

        PremiumPayment.objects.get_or_create(
            policy=policy1, transaction_id="DEMO-TXN-001",
            defaults={
                "payment_date": today - timedelta(days=10), "amount": policy1.premium_amount,
                "payment_method": "upi", "status": "paid", "receipt_number": "DEMO-R-001",
            },
        )
        PremiumPayment.objects.get_or_create(
            policy=policy2, transaction_id="DEMO-TXN-002",
            defaults={
                "payment_date": today, "amount": policy2.premium_amount,
                "payment_method": "card", "status": "pending", "receipt_number": "DEMO-R-002",
            },
        )
        Claim.objects.get_or_create(
            claim_number="CLM-DEMO-001",
            defaults={
                "policy": policy1, "customer": customer, "incident_date": today - timedelta(days=5),
                "incident_description": "Synthetic sample health claim.", "claim_amount": Decimal("25000.00"),
                "status": "pending",
            },
        )
        Claim.objects.get_or_create(
            claim_number="CLM-DEMO-002",
            defaults={
                "policy": policy2, "customer": customer2, "incident_date": today - timedelta(days=12),
                "incident_description": "Synthetic sample motor claim for review.", "claim_amount": Decimal("42000.00"),
                "status": "under_review",
            },
        )
        PolicyRenewal.objects.get_or_create(
            policy=policy1, renewal_date=policy1.end_date,
            defaults={"new_premium": Decimal("13000.00"), "old_premium": policy1.premium_amount},
        )

        self.stdout.write(self.style.SUCCESS("Synthetic demo records and five demo accounts are ready."))
        self.stdout.write("demo_customer / CustomerDemo123!  (customer)")
        self.stdout.write("demo_customer2 / CustomerDemo123! (customer)")
        self.stdout.write("demo_agent / AgentDemo123!          (agent)")
        self.stdout.write("demo_agent2 / AgentDemo123!         (agent)")
        self.stdout.write("demo_manager / ManagerDemo123!     (admin; local demo only)")
