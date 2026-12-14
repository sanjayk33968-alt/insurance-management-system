from django import forms
from .models import Agent,Claim,ClaimDocument,Commission,InsuranceCompany,InsuranceProduct,Policy,PolicyHolder,PolicyRenewal,PremiumPayment
class BootstrapModelForm(forms.ModelForm):
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs)
  for field in self.fields.values(): field.widget.attrs["class"]=(field.widget.attrs.get("class","")+" form-control").strip()
class PolicyForm(BootstrapModelForm):
 class Meta: model=Policy; fields="__all__"
class PolicyHolderForm(BootstrapModelForm):
 class Meta: model=PolicyHolder; fields="__all__"
class ClaimForm(BootstrapModelForm):
 class Meta: model=Claim; fields="__all__"
class ClaimDocumentForm(BootstrapModelForm):
 class Meta: model=ClaimDocument; fields="__all__"
class PremiumPaymentForm(BootstrapModelForm):
 class Meta: model=PremiumPayment; fields="__all__"
class AgentForm(BootstrapModelForm):
 class Meta: model=Agent; fields="__all__"
class CommissionForm(BootstrapModelForm):
 class Meta: model=Commission; fields="__all__"
class PolicyRenewalForm(BootstrapModelForm):
 class Meta: model=PolicyRenewal; fields="__all__"
class InsuranceCompanyForm(BootstrapModelForm):
 class Meta: model=InsuranceCompany; fields="__all__"
class InsuranceProductForm(BootstrapModelForm):
 class Meta: model=InsuranceProduct; fields="__all__"
