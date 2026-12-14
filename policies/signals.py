from decimal import Decimal, ROUND_HALF_UP
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Agent, Commission, Policy

def sync_commission(policy):
    if not policy.agent_id:
        return
    agent = Agent.objects.filter(user_id=policy.agent_id).first()
    if agent is None:
        return
    amount = (policy.premium_amount * agent.commission_rate / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    commission, created = Commission.objects.get_or_create(
        agent=agent, policy=policy,
        defaults={"rate": agent.commission_rate, "amount": amount},
    )
    if not created and not commission.is_paid and (commission.rate != agent.commission_rate or commission.amount != amount):
        commission.rate = agent.commission_rate
        commission.amount = amount
        commission.save(update_fields=["rate", "amount", "updated_at"])

@receiver(post_save, sender=Policy)
def create_policy_commission(sender, instance, **kwargs):
    sync_commission(instance)

@receiver(post_save, sender=Agent)
def sync_agent_policy_commissions(sender, instance, **kwargs):
    for policy in instance.user.sold_policies.all():
        sync_commission(policy)
