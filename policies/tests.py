from datetime import date, timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from policies.models import Agent, Claim, ClaimDocument, Commission, InsuranceCompany, Policy, PolicyRenewal, PremiumPayment

User=get_user_model()

class InsuranceWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.customer=User.objects.create_user("customer",email="customer@example.test",password="SafePass123!")
        cls.agent_user=User.objects.create_user("agent",email="agent@example.test",password="SafePass123!")
        cls.staff=User.objects.create_user("reviewer",email="reviewer@example.test",password="SafePass123!",is_staff=True)
        cls.other_customer=User.objects.create_user("other_customer",email="other@example.test",password="SafePass123!")
        cls.other_agent_user=User.objects.create_user("other_agent",email="other-agent@example.test",password="SafePass123!")
        cls.company=InsuranceCompany.objects.create(name="Sample Insurance",code="SAMPLE",address="Sample address",phone="1234567890",email="company@example.test")
        cls.agent=Agent.objects.create(user=cls.agent_user,agent_code="AG-01",company=cls.company,phone="1234567890",address="Sample address",license_number="LIC-01",license_expiry=date.today()+timedelta(days=365),commission_rate=Decimal("5.00"))
        cls.other_agent=Agent.objects.create(user=cls.other_agent_user,agent_code="AG-02",company=cls.company,phone="1234567891",address="Another address",license_number="LIC-02",license_expiry=date.today()+timedelta(days=365),commission_rate=Decimal("5.00"))
        cls.policy=Policy.objects.create(policy_number="POL-001",policy_type="health",customer=cls.customer,company=cls.company,agent=cls.agent_user,start_date=date.today(),end_date=date.today()+timedelta(days=365),premium_amount=Decimal("1000.00"),sum_insured=Decimal("100000.00"),status="active",payment_frequency="yearly",next_due_date=date.today()+timedelta(days=30))
        cls.claim=Claim.objects.create(claim_number="CLM-001",policy=cls.policy,customer=cls.customer,incident_date=date.today(),incident_description="Sample insured event",claim_amount=Decimal("500.00"))
        cls.other_policy=Policy.objects.create(policy_number="POL-OTHER",policy_type="auto",customer=cls.other_customer,company=cls.company,agent=cls.other_agent_user,start_date=date.today(),end_date=date.today()+timedelta(days=365),premium_amount=Decimal("2000.00"),sum_insured=Decimal("200000.00"),status="active",payment_frequency="yearly",next_due_date=date.today()+timedelta(days=30))
        cls.other_claim=Claim.objects.create(claim_number="CLM-OTHER",policy=cls.other_policy,customer=cls.other_customer,incident_date=date.today(),incident_description="Other customer's claim",claim_amount=Decimal("700.00"))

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
        response=self.client.post(f"/claims/{self.claim.pk}/review/",{"action":"pay","payment_reference":"CLM-PAY-001"})
        self.assertEqual(response.status_code,302)
        self.claim.refresh_from_db(); self.assertEqual(self.claim.status,"paid"); self.assertEqual(self.claim.payment_reference,"CLM-PAY-001"); self.assertIsNotNone(self.claim.payment_date)
        proof=SimpleUploadedFile("evidence.txt",b"sample evidence",content_type="text/plain")
        response=self.client.post("/claimdocument/new/",{"claim":self.claim.pk,"document_type":"Supporting evidence","file":proof,"description":"Synthetic test upload"})
        self.assertEqual(response.status_code,302); self.assertEqual(ClaimDocument.objects.filter(claim=self.claim).count(),1)

    def test_renewal_updates_policy(self):
        renewal=PolicyRenewal.objects.create(policy=self.policy,renewal_date=date.today(),new_premium=Decimal("1200.00"),old_premium=self.policy.premium_amount)
        response=self.client.post(f"/renewals/{renewal.pk}/record/")
        self.assertEqual(response.status_code,302)
        renewal.refresh_from_db(); self.policy.refresh_from_db()
        self.assertTrue(renewal.is_renewed); self.assertEqual(self.policy.premium_amount,Decimal("1200.00")); self.assertEqual(self.policy.start_date,date.today())

    def test_policy_status_and_premium_payment_actions(self):
        response=self.client.post(f"/policy/{self.policy.pk}/status/",{"status":"lapsed"})
        self.assertEqual(response.status_code,302)
        self.policy.refresh_from_db(); self.assertEqual(self.policy.status,"lapsed")
        payment=PremiumPayment.objects.create(policy=self.policy,payment_date=date.today()-timedelta(days=1),amount=Decimal("1000.00"),payment_method="upi",status="pending")
        response=self.client.post(f"/payments/{payment.pk}/status/",{"action":"mark_paid","transaction_id":"TXN-PAID-1","receipt_number":"R-PAID-1"})
        self.assertEqual(response.status_code,302)
        payment.refresh_from_db(); self.assertEqual(payment.status,"paid"); self.assertEqual(payment.transaction_id,"TXN-PAID-1"); self.assertEqual(payment.receipt_number,"R-PAID-1")

    def test_policy_list_type_and_status_filters(self):
        response=self.client.get("/policy/?filter=active&type=health")
        self.assertContains(response,"POL-001"); self.assertNotContains(response,"POL-OTHER")
        response=self.client.get("/policy/?filter=cancelled&type=auto")
        self.assertNotContains(response,"POL-OTHER")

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

    def test_customer_signup_and_customer_data_isolation(self):
        self.client.logout()
        response=self.client.post("/signup/",{
            "username":"new_customer","first_name":"New","last_name":"Customer",
            "email":"new-customer@example.test","account_type":"customer",
            "password1":"Str0ngDemoPass!","password2":"Str0ngDemoPass!",
        })
        self.assertEqual(response.status_code,302)
        new_user=User.objects.get(username="new_customer")
        self.assertEqual(new_user.email,"new-customer@example.test")
        self.assertFalse(new_user.is_staff)
        self.client.force_login(new_user)
        response=self.client.get("/claim/new/")
        self.assertContains(response,"No active policy is assigned to this account")

        self.client.force_login(self.customer)
        response=self.client.get("/policy/")
        self.assertContains(response,"POL-001")
        self.assertNotContains(response,"POL-OTHER")
        self.assertEqual(self.client.get(f"/policy/{self.other_policy.pk}/").status_code,404)
        self.assertEqual(self.client.get("/policy/new/").status_code,403)

        response=self.client.post("/claim/new/",{
            "policy":self.policy.pk,"incident_date":date.today().isoformat(),
            "incident_description":"Customer submitted claim","claim_amount":"250.00",
            "customer":self.other_customer.pk,"status":"approved","claim_number":"FORGED-CLAIM",
        })
        self.assertEqual(response.status_code,302)
        submitted=Claim.objects.get(incident_description="Customer submitted claim")
        self.assertEqual(submitted.customer,self.customer)
        self.assertEqual(submitted.status,"pending")
        self.assertNotEqual(submitted.claim_number,"FORGED-CLAIM")

        api=APIClient(); api.force_authenticate(user=self.customer)
        response=api.get("/api/policies/")
        self.assertEqual(response.status_code,200)
        self.assertEqual({item["policy_number"] for item in response.data["results"]},{"POL-001"})
        response=api.get("/api/claims/")
        self.assertIn("CLM-001",{item["claim_number"] for item in response.data["results"]})
        self.assertNotIn("CLM-OTHER",{item["claim_number"] for item in response.data["results"]})
        self.assertEqual(api.get(f"/api/claims/{self.other_claim.pk}/").status_code,404)
        response=api.post("/api/policies/",{"policy_number":"FORGED-POLICY"},format="json")
        self.assertEqual(response.status_code,403)
        response=api.post("/api/claims/",{
            "policy":self.policy.pk,"incident_date":date.today().isoformat(),
            "incident_description":"API submitted customer claim","claim_amount":"100.00",
            "customer":self.other_customer.pk,"status":"approved",
        },format="json")
        self.assertEqual(response.status_code,201)
        api_claim=Claim.objects.get(incident_description="API submitted customer claim")
        self.assertEqual(api_claim.customer,self.customer)
        self.assertEqual(api_claim.status,"pending")
        response=api.post("/api/claims/",{
            "policy":self.other_policy.pk,"incident_date":date.today().isoformat(),
            "incident_description":"Cross-account claim","claim_amount":"100.00",
        },format="json")
        self.assertEqual(response.status_code,400)
        self.assertEqual(self.client.get("/reports/policies/pdf/").status_code,403)

    def test_agent_only_sees_assigned_business(self):
        self.client.force_login(self.agent_user)
        response=self.client.get("/policy/")
        self.assertContains(response,"POL-001")
        self.assertNotContains(response,"POL-OTHER")
        self.assertEqual(self.client.get(f"/claim/{self.other_claim.pk}/").status_code,404)
        self.assertEqual(self.client.get("/commission/new/").status_code,403)

    def test_agent_signup_creates_agent_profile(self):
        self.client.logout()
        response=self.client.post("/signup/",{
            "username":"new_agent","first_name":"New","last_name":"Agent",
            "email":"new-agent@example.test","account_type":"agent","company":self.company.pk,
            "phone":"9876543210","address":"Sample City","license_number":"NEW-LIC-01",
            "license_expiry":(date.today()+timedelta(days=365)).isoformat(),
            "password1":"Str0ngDemoPass!","password2":"Str0ngDemoPass!",
        })
        self.assertEqual(response.status_code,302)
        user=User.objects.get(username="new_agent")
        self.assertEqual(user.agent_profile.company,self.company)
        self.assertFalse(user.is_staff)

    def test_signin_portals_and_dashboards_are_separate(self):
        self.client.logout()
        response=self.client.post("/login/customer/",{"username":self.customer.username,"password":"SafePass123!"})
        self.assertEqual(response.status_code,302)
        dashboard=self.client.get("/")
        self.assertContains(dashboard,"CUSTOMER PORTAL")
        self.assertContains(dashboard,"My policies")
        self.assertContains(dashboard,"Payments due")
        self.assertContains(dashboard,"Renewals in 60 days")
        self.assertNotContains(dashboard,"Manager console")

        self.client.logout()
        response=self.client.post("/login/customer/",{"username":self.agent_user.username,"password":"SafePass123!"})
        self.assertEqual(response.status_code,200)
        self.assertContains(response,"does not belong to the selected sign-in portal")

        response=self.client.post("/login/agent/",{"username":self.agent_user.username,"password":"SafePass123!"})
        self.assertEqual(response.status_code,302)
        dashboard=self.client.get("/")
        self.assertContains(dashboard,"AGENT WORKSPACE")
        self.assertContains(dashboard,"Assigned policies")
        self.assertContains(dashboard,"Customers")
        self.assertContains(dashboard,"Unpaid commission")
        self.assertNotContains(dashboard,"Manager console")

        self.client.logout()
        response=self.client.post("/login/manager/",{"username":self.staff.username,"password":"SafePass123!"})
        self.assertEqual(response.status_code,302)
        dashboard=self.client.get("/")
        self.assertContains(dashboard,"MANAGER CONSOLE")
        self.assertContains(dashboard,"Management")
        self.assertContains(dashboard,"Claims pending")
        self.assertContains(dashboard,"Premiums collected")

    def test_signup_routes_lock_customer_and_agent_roles(self):
        self.client.logout()
        customer_form=self.client.get("/signup/customer/")
        agent_form=self.client.get("/signup/agent/")
        self.assertEqual(customer_form.status_code,200)
        self.assertContains(customer_form,'name="account_type" value="customer"')
        self.assertEqual(agent_form.status_code,200)
        self.assertContains(agent_form,'name="account_type" value="agent"')
        response=self.client.post("/signup/customer/",{
            "username":"role_tamper","first_name":"Role","last_name":"Tamper",
            "email":"role-tamper@example.test","account_type":"agent",
            "password1":"Str0ngDemoPass!","password2":"Str0ngDemoPass!",
        })
        self.assertEqual(response.status_code,200)
        self.assertFalse(User.objects.filter(username="role_tamper").exists())
