from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from . import models,serializers
class SecureViewSet(viewsets.ModelViewSet):
 permission_classes=[IsAuthenticated]
class InsuranceCompanyViewSet(SecureViewSet):
 queryset=models.InsuranceCompany.objects.all(); serializer_class=serializers.InsuranceCompanySerializer
class PolicyViewSet(SecureViewSet):
 queryset=models.Policy.objects.select_related("customer","company","agent").all(); serializer_class=serializers.PolicySerializer
class PolicyHolderViewSet(SecureViewSet):
 queryset=models.PolicyHolder.objects.select_related("user","policy").all(); serializer_class=serializers.PolicyHolderSerializer
class ClaimViewSet(SecureViewSet):
 queryset=models.Claim.objects.select_related("policy","customer","reviewed_by").all(); serializer_class=serializers.ClaimSerializer
class ClaimDocumentViewSet(SecureViewSet):
 queryset=models.ClaimDocument.objects.select_related("claim").all(); serializer_class=serializers.ClaimDocumentSerializer
class PremiumPaymentViewSet(SecureViewSet):
 queryset=models.PremiumPayment.objects.select_related("policy").all(); serializer_class=serializers.PremiumPaymentSerializer
class AgentViewSet(SecureViewSet):
 queryset=models.Agent.objects.select_related("user","company").all(); serializer_class=serializers.AgentSerializer
class CommissionViewSet(SecureViewSet):
 queryset=models.Commission.objects.select_related("agent","policy").all(); serializer_class=serializers.CommissionSerializer
class PolicyRenewalViewSet(SecureViewSet):
 queryset=models.PolicyRenewal.objects.select_related("policy").all(); serializer_class=serializers.PolicyRenewalSerializer
class InsuranceProductViewSet(SecureViewSet):
 queryset=models.InsuranceProduct.objects.select_related("company").all(); serializer_class=serializers.InsuranceProductSerializer
