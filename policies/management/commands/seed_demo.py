from datetime import date,timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from policies.models import InsuranceCompany,InsuranceProduct,Policy,Agent,PremiumPayment,Claim,PolicyRenewal
User=get_user_model()
class Command(BaseCommand):
 help="Create synthetic sample records for demonstration."
 def handle(self,*args,**opts):
  cust,_=User.objects.get_or_create(username="demo_customer",defaults={"email":"customer@example.local","first_name":"Demo","last_name":"Customer"});cust.set_password("ChangeMe123!");cust.save()
  au,_=User.objects.get_or_create(username="demo_agent",defaults={"email":"agent@example.local","first_name":"Demo","last_name":"Agent"});au.set_password("ChangeMe123!");au.save()
  co,_=InsuranceCompany.objects.get_or_create(code="DEMO",defaults={"name":"Demo Insurance Co.","address":"Sample address","phone":"0000000000","email":"info@example.local"})
  ag,_=Agent.objects.get_or_create(agent_code="AG-DEMO",defaults={"user":au,"company":co,"phone":"0000000000","address":"Sample address","license_number":"DEMO-LIC","license_expiry":date.today()+timedelta(days=365),"commission_rate":Decimal("5")})
  InsuranceProduct.objects.get_or_create(company=co,name="Demo Health Plan",defaults={"type":"health","description":"Synthetic demo product","min_amount":10000,"max_amount":1000000,"premium_rate":Decimal("2.5")})
  p,_=Policy.objects.get_or_create(policy_number="POL-DEMO-001",defaults={"policy_type":"health","customer":cust,"company":co,"agent":au,"start_date":date.today()-timedelta(days=30),"end_date":date.today()+timedelta(days=335),"premium_amount":Decimal("12500"),"sum_insured":Decimal("500000"),"status":"active","payment_frequency":"yearly","next_due_date":date.today()+timedelta(days=20)})
  PremiumPayment.objects.get_or_create(policy=p,payment_date=date.today()-timedelta(days=10),defaults={"amount":p.premium_amount,"payment_method":"upi","transaction_id":"DEMO-TXN-001","status":"paid","receipt_number":"DEMO-R-001"})
  Claim.objects.get_or_create(claim_number="CLM-DEMO-001",defaults={"policy":p,"customer":cust,"incident_date":date.today()-timedelta(days=5),"incident_description":"Synthetic sample claim.","claim_amount":Decimal("25000"),"status":"pending"})
  PolicyRenewal.objects.get_or_create(policy=p,renewal_date=p.end_date,defaults={"new_premium":Decimal("13000"),"old_premium":p.premium_amount})
  self.stdout.write(self.style.SUCCESS("Demo data created; demo password is ChangeMe123!"))
