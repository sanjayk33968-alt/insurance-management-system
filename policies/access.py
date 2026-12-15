from . import models


def user_agent(user):
    if not user.is_authenticated:
        return None
    try:
        return user.agent_profile
    except models.Agent.DoesNotExist:
        return None


def account_role(user):
    if user.is_staff:
        return "staff"
    return "agent" if user_agent(user) else "customer"


def scoped_queryset(model, user):
    """Return only rows the signed-in user may see; staff can see all records."""
    queryset = model.objects.all()
    if not user.is_authenticated:
        return queryset.none()
    if user.is_staff:
        return queryset

    role = account_role(user)
    filters = {
        models.Policy: {"agent_id": user.pk} if role == "agent" else {"customer_id": user.pk},
        models.PolicyHolder: {"policy__agent_id": user.pk} if role == "agent" else {"user_id": user.pk, "policy__customer_id": user.pk},
        models.Claim: {"policy__agent_id": user.pk} if role == "agent" else {"customer_id": user.pk, "policy__customer_id": user.pk},
        models.ClaimDocument: {"claim__policy__agent_id": user.pk} if role == "agent" else {"claim__customer_id": user.pk, "claim__policy__customer_id": user.pk},
        models.PremiumPayment: {"policy__agent_id": user.pk} if role == "agent" else {"policy__customer_id": user.pk},
        models.Agent: {"user_id": user.pk} if role == "agent" else None,
        models.Commission: {"agent__user_id": user.pk} if role == "agent" else None,
        models.PolicyRenewal: {"policy__agent_id": user.pk} if role == "agent" else {"policy__customer_id": user.pk},
        # Companies and products are shared reference data and are read-only to non-staff.
        models.InsuranceCompany: {},
        models.InsuranceProduct: {},
    }
    lookup = filters.get(model)
    if lookup is None:
        return queryset.none()
    return queryset.filter(**lookup).distinct()


def can_create(user, model):
    if user.is_staff:
        return True
    return account_role(user) == "customer" and model in (models.Claim, models.ClaimDocument)


def can_change(user, model):
    return user.is_staff
