from rest_framework.routers import DefaultRouter
from . import api
router=DefaultRouter()
for prefix,view,base in [("companies",api.InsuranceCompanyViewSet,"company"),("policies",api.PolicyViewSet,"policy"),("policyholders",api.PolicyHolderViewSet,"policyholder"),("claims",api.ClaimViewSet,"claim"),("claim-documents",api.ClaimDocumentViewSet,"claimdocument"),("premium-payments",api.PremiumPaymentViewSet,"payment"),("agents",api.AgentViewSet,"agent"),("commissions",api.CommissionViewSet,"commission"),("renewals",api.PolicyRenewalViewSet,"renewal"),("products",api.InsuranceProductViewSet,"product")]:router.register(prefix,view,basename=base)
urlpatterns=router.urls
