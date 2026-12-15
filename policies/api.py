import uuid

from rest_framework import permissions, viewsets

from . import models, serializers
from .access import account_role, scoped_queryset


class RoleAccess(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS or request.user.is_staff:
            return True
        return (
            request.method == "POST"
            and account_role(request.user) == "customer"
            and getattr(view, "model", None) in (models.Claim, models.ClaimDocument)
        )


class SecureViewSet(viewsets.ModelViewSet):
    permission_classes = [RoleAccess]
    model = None

    def get_queryset(self):
        return scoped_queryset(self.model, self.request.user)

    def get_serializer(self, *args, **kwargs):
        serializer = super().get_serializer(*args, **kwargs)
        user = self.request.user
        fields = serializer.child.fields if getattr(serializer, "many", False) else serializer.fields
        if not user.is_staff and self.model is models.Claim:
            readonly = (
                "claim_number", "customer", "claim_date", "approved_amount", "status",
                "reviewed_by", "review_notes", "payment_date", "payment_reference",
                "created_at", "updated_at",
            )
            for name in readonly:
                if name in fields:
                    fields[name].read_only = True
            fields["policy"].queryset = models.Policy.objects.filter(customer=user, status="active")
        elif not user.is_staff and self.model is models.ClaimDocument and "claim" in fields:
            fields["claim"].queryset = models.Claim.objects.filter(customer=user, policy__customer=user)
        return serializer

    def perform_create(self, serializer):
        if self.model is models.Claim and not self.request.user.is_staff:
            serializer.save(customer=self.request.user, claim_number="CLM-" + uuid.uuid4().hex[:10].upper())
            return
        serializer.save()


class InsuranceCompanyViewSet(SecureViewSet):
    model = models.InsuranceCompany
    queryset = models.InsuranceCompany.objects.all()
    serializer_class = serializers.InsuranceCompanySerializer


class PolicyViewSet(SecureViewSet):
    model = models.Policy
    queryset = models.Policy.objects.select_related("customer", "company", "agent").all()
    serializer_class = serializers.PolicySerializer


class PolicyHolderViewSet(SecureViewSet):
    model = models.PolicyHolder
    queryset = models.PolicyHolder.objects.select_related("user", "policy").all()
    serializer_class = serializers.PolicyHolderSerializer


class ClaimViewSet(SecureViewSet):
    model = models.Claim
    queryset = models.Claim.objects.select_related("policy", "customer", "reviewed_by").all()
    serializer_class = serializers.ClaimSerializer


class ClaimDocumentViewSet(SecureViewSet):
    model = models.ClaimDocument
    queryset = models.ClaimDocument.objects.select_related("claim").all()
    serializer_class = serializers.ClaimDocumentSerializer


class PremiumPaymentViewSet(SecureViewSet):
    model = models.PremiumPayment
    queryset = models.PremiumPayment.objects.select_related("policy").all()
    serializer_class = serializers.PremiumPaymentSerializer


class AgentViewSet(SecureViewSet):
    model = models.Agent
    queryset = models.Agent.objects.select_related("user", "company").all()
    serializer_class = serializers.AgentSerializer


class CommissionViewSet(SecureViewSet):
    model = models.Commission
    queryset = models.Commission.objects.select_related("agent", "policy").all()
    serializer_class = serializers.CommissionSerializer


class PolicyRenewalViewSet(SecureViewSet):
    model = models.PolicyRenewal
    queryset = models.PolicyRenewal.objects.select_related("policy").all()
    serializer_class = serializers.PolicyRenewalSerializer


class InsuranceProductViewSet(SecureViewSet):
    model = models.InsuranceProduct
    queryset = models.InsuranceProduct.objects.select_related("company").all()
    serializer_class = serializers.InsuranceProductSerializer
