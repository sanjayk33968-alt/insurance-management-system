import secrets
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from .models import Agent,Claim,ClaimDocument,Commission,InsuranceCompany,InsuranceProduct,Policy,PolicyHolder,PolicyRenewal,PremiumPayment

User=get_user_model()

class SignUpForm(UserCreationForm):
 ACCOUNT_TYPES=(('customer','Customer'),('agent','Insurance agent'))
 account_type=forms.ChoiceField(choices=ACCOUNT_TYPES,widget=forms.Select(attrs={'data-account-type':'true'}))
 first_name=forms.CharField(max_length=150)
 last_name=forms.CharField(max_length=150)
 email=forms.EmailField()
 company=forms.ModelChoiceField(queryset=InsuranceCompany.objects.none(),required=False)
 phone=forms.CharField(max_length=15,required=False)
 address=forms.CharField(widget=forms.Textarea(attrs={'rows':2}),required=False)
 license_number=forms.CharField(max_length=50,required=False)
 license_expiry=forms.DateField(required=False,widget=forms.DateInput(attrs={'type':'date'}))

 class Meta(UserCreationForm.Meta):
  model=User
  fields=('username','first_name','last_name','email','account_type','company','phone','address','license_number','license_expiry')

 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs)
  self.fields['company'].queryset=InsuranceCompany.objects.filter(is_active=True).order_by('name')
  for field in self.fields.values():
   field.widget.attrs['class']=(field.widget.attrs.get('class','')+' form-control').strip()

 def clean_email(self):
  email=self.cleaned_data['email'].strip().lower()
  if User.objects.filter(email__iexact=email).exists():
   raise forms.ValidationError('An account with this email already exists.')
  return email

 def clean(self):
  data=super().clean()
  if data.get('account_type')=='agent':
   for name in ('company','phone','address','license_number','license_expiry'):
    if not data.get(name):
     self.add_error(name,'This field is required for agent registration.')
  return data

 def save(self):
  user=super().save(commit=False)
  user.first_name=self.cleaned_data['first_name']
  user.last_name=self.cleaned_data['last_name']
  user.email=self.cleaned_data['email']
  user.save()
  if self.cleaned_data['account_type']=='agent':
   agent_code='AG-'+secrets.token_hex(4).upper()
   while Agent.objects.filter(agent_code=agent_code).exists():
    agent_code='AG-'+secrets.token_hex(4).upper()
   Agent.objects.create(
    user=user,agent_code=agent_code,company=self.cleaned_data['company'],
    phone=self.cleaned_data['phone'],address=self.cleaned_data['address'],
    license_number=self.cleaned_data['license_number'],license_expiry=self.cleaned_data['license_expiry'],
   )
  return user

class BootstrapModelForm(forms.ModelForm):
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs)
  for field in self.fields.values(): field.widget.attrs["class"]=(field.widget.attrs.get("class","")+" form-control").strip()

class CustomerClaimForm(BootstrapModelForm):
 class Meta:
  model=Claim
  fields=('policy','incident_date','incident_description','claim_amount')
  widgets={'incident_date':forms.DateInput(attrs={'type':'date'})}

 def __init__(self,*args,user,**kwargs):
  super().__init__(*args,**kwargs)
  self.fields['policy'].queryset=Policy.objects.filter(customer=user,status='active').order_by('policy_number')

class CustomerClaimDocumentForm(BootstrapModelForm):
 class Meta:
  model=ClaimDocument
  fields=('claim','document_type','file','description')

 def __init__(self,*args,user,**kwargs):
  super().__init__(*args,**kwargs)
  self.fields['claim'].queryset=Claim.objects.filter(customer=user,policy__customer=user).order_by('-created_at')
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
