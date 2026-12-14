from django.contrib import admin
from .models import Agent,Claim,ClaimDocument,Commission,InsuranceCompany,InsuranceProduct,Policy,PolicyHolder,PolicyRenewal,PremiumPayment
@admin.register(InsuranceCompany)
class CompanyAdmin(admin.ModelAdmin):
 list_display=("name","code","email","is_active"); search_fields=("name","code","email"); list_filter=("is_active",)
@admin.register(Policy)
class PolicyAdmin(admin.ModelAdmin):
 list_display=("policy_number","policy_type","customer","company","agent","status","next_due_date"); search_fields=("policy_number","customer__username"); list_filter=("policy_type","status","company")
@admin.register(Claim)
class ClaimAdmin(admin.ModelAdmin):
 list_display=("claim_number","policy","customer","claim_amount","status","claim_date"); search_fields=("claim_number","policy__policy_number"); list_filter=("status","claim_date")
@admin.register(PremiumPayment)
class PaymentAdmin(admin.ModelAdmin):
 list_display=("policy","payment_date","amount","payment_method","status"); list_filter=("status","payment_method")
@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
 list_display=("agent_code","user","company","commission_rate","is_active","license_expiry"); list_filter=("is_active","company")
@admin.register(PolicyHolder)
class HolderAdmin(admin.ModelAdmin):
 list_display=("first_name","last_name","email","phone","policy"); search_fields=("first_name","last_name","email")
@admin.register(ClaimDocument)
class DocumentAdmin(admin.ModelAdmin):
 list_display=("claim","document_type","uploaded_at")
@admin.register(Commission)
class CommissionAdmin(admin.ModelAdmin):
 list_display=("agent","policy","amount","rate","is_paid","paid_date"); list_filter=("is_paid",)
@admin.register(PolicyRenewal)
class RenewalAdmin(admin.ModelAdmin):
 list_display=("policy","renewal_date","old_premium","new_premium","is_renewed"); list_filter=("is_renewed","renewal_date")
@admin.register(InsuranceProduct)
class ProductAdmin(admin.ModelAdmin):
 list_display=("name","company","type","min_amount","max_amount","is_active"); list_filter=("type","is_active","company")
