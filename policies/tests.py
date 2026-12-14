from datetime import date, timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from policies.models import Agent, Claim, ClaimDocument, Commission, InsuranceCompany, Policy, PolicyRenewal

User=get_user_model()

class InsuranceWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.customer=User.objects.create_user("customer",email="customer@example.test",password="SafePass123!")
        cls.agent_user=User.objects.create_user("agent",email="agent@example.test",password="SafePass123!")
        cls.staff=User.objects.create_user("reviewer",email="reviewer@example.test",password="SafePass123!",is_staff=True)
        cls.company=InsuranceCompany.objects.create(name="Sample Insurance",code="SAMPLE",address="Sample address",phone="1234567890",email="company@example.test")
        cls.agent=Agent.objects.create(user=cls.agent_user,agent_code="AG-01",company=cls.company,phone="1234567890",address="Sample address",license_number="LIC-01",license_expiry=date.today()+timedelta(days=365),commission_rate=Decimal("5.00"))
        cls.policy=Policy.objects.create(policy_number="POL-001",policy_type="health",customer=cls.customer,company=cls.company,agent=cls.agent_user,start_date=date.today(),end_date=date.today()+timedelta(days=365),premium_amount=Decimal("1000.00"),sum_insured=Decimal("100000.00"),status="active",payment_frequency="yearly",next_due_date=date.today()+timedelta(days=30))
        cls.claim=Claim.objects.create(claim_number="CLM-001",policy=cls.policy,customer=cls.customer,incident_date=date.today(),incident_description="Sample insured event",claim_amount=Decimal("500.00"))

    def setUp(self):
        self.client.force_login(self.staff)

    def test_policy_crud_and_search(self):
        response=self.client.post("/policy/new/",{"policy_number":"POL-002","policy_type":"auto","customer":self.customer.pk,"company":self.company.pk,"agent":self.agent_user.pk,"start_date":date.today().isoformat(),"end_date":(date.today()+timedelta(days=365)).isoformat(),"premium_amount":"2000.00","sum_insured":"200000.00","status":"active","payment_frequency":"yearly","next_due_date":(date.today()+timedelta(days=30)).isoformat()})
        self.assertEqual(response.status_code,302)
        policy=Policy.objects.get(policy_number="POL-002")
        self.assertEqual(self.client.get("/policy/?q=POL-002").status_code,200)
        response=self.client.post(f"/policy/{policy.pk}/edit/",{"policy_number":"POL-002","policy_type":"auto","customer":self.customer.pk,"company":self.company.pk,"agent":self.agent_user.pk,"start_date":policy.start_date.isoformat(),"end_date":policy.end_date.isoformat(),"premium_amount":"2500.00","sum_insured":"200000.00","status":"active","payment_frequency":"yearly","next_due_date":policy.next_due_date.isoformat()})
        self.assertEqual(response.status_code,302)
        policy.refresh_from_db(); self.assertEqual(policy.premium_amount,Decimal("2500.00"))
        self.assertEqual(self.client.post(f"/policy/{policy.pk}/delete/").status_code,302)
        self.assertFalse(Policy.objects.filter(pk=policy.pk).exists())

    def test_commission_is_calculated_and_refreshed(self):
        commission=Commission.objects.get(agent=self.agent,policy=self.policy)
        self.assertEqual(commission.amount,Decimal("50.00"))
        self.policy.premium_amount=Decimal("2000.00"); self.policy.save()
        commission.refresh_from_db(); self.assertEqual(commission.amount,Decimal("100.00"))
        commission.is_paid=True; commission.save()
        self.policy.premium_amount=Decimal("3000.00"); self.policy.save()
        commission.refresh_from_db(); self.assertEqual(commission.amount,Decimal("100.00"))

    def test_claim_review_and_document_upload(self):
        response=self.client.post(f"/claims/{self.claim.pk}/review/",{"action":"approve","approved_amount":"400.00","review_notes":"Verified"})
        self.assertEqual(response.status_code,302)
        self.claim.refresh_from_db(); self.assertEqual(self.claim.status,"approved"); self.assertEqual(self.claim.approved_amount,Decimal("400.00")); self.assertEqual(self.claim.reviewed_by,self.staff)
        proof=SimpleUploadedFile("evidence.txt",b"sample evidence",content_type="text/plain")
        response=self.client.post("/claimdocument/new/",{"claim":self.claim.pk,"document_type":"Supporting evidence","file":proof,"description":"Synthetic test upload"})
        self.assertEqual(response.status_code,302); self.assertEqual(ClaimDocument.objects.filter(claim=self.claim).count(),1)

    def test_renewal_updates_policy(self):
        renewal=PolicyRenewal.objects.create(policy=self.policy,renewal_date=date.today(),new_premium=Decimal("1200.00"),old_premium=self.policy.premium_amount)
        response=self.client.post(f"/renewals/{renewal.pk}/record/")
        self.assertEqual(response.status_code,302)
        renewal.refresh_from_db(); self.policy.refresh_from_db()
        self.assertTrue(renewal.is_renewed); self.assertEqual(self.policy.premium_amount,Decimal("1200.00")); self.assertEqual(self.policy.start_date,date.today())

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_reminder_command_sends_only_selected_due_dates(self):
        self.policy.next_due_date=date.today()+timedelta(days=7); self.policy.save()
        renewal=PolicyRenewal.objects.create(policy=self.policy,renewal_date=date.today()+timedelta(days=7),new_premium=Decimal("1100.00"),old_premium=self.policy.premium_amount)
        call_command("send_reminders",days="7,0")
        self.assertEqual(len(mail.outbox),2)
        self.assertTrue(any("Premium" in message.subject for message in mail.outbox))
        self.assertTrue(any("renewal" in message.subject.lower() for message in mail.outbox))

    def test_all_report_exports_and_authenticated_api(self):
        for dataset in ("policies","claims","payments","commissions","agents","renewals"):
            for kind in ("pdf","xlsx"):
                response=self.client.get(f"/reports/{dataset}/{kind}/")
                self.assertEqual(response.status_code,200,(dataset,kind))
                self.assertIn("attachment",response["Content-Disposition"])
        self.assertEqual(self.client.get("/api/policies/").status_code,200)
