from rest_framework import serializers
from .models import Agent,Claim,ClaimDocument,Commission,InsuranceCompany,InsuranceProduct,Policy,PolicyHolder,PolicyRenewal,PremiumPayment
class InsuranceCompanySerializer(serializers.ModelSerializer):
 class Meta: model=InsuranceCompany; fields="__all__"
class PolicySerializer(serializers.ModelSerializer):
 class Meta: model=Policy; fields="__all__"
class PolicyHolderSerializer(serializers.ModelSerializer):
 class Meta: model=PolicyHolder; fields="__all__"
class ClaimSerializer(serializers.ModelSerializer):
 class Meta: model=Claim; fields="__all__"
class ClaimDocumentSerializer(serializers.ModelSerializer):
 class Meta: model=ClaimDocument; fields="__all__"
class PremiumPaymentSerializer(serializers.ModelSerializer):
 class Meta: model=PremiumPayment; fields="__all__"
class AgentSerializer(serializers.ModelSerializer):
 class Meta: model=Agent; fields="__all__"
class CommissionSerializer(serializers.ModelSerializer):
 class Meta: model=Commission; fields="__all__"
class PolicyRenewalSerializer(serializers.ModelSerializer):
 class Meta: model=PolicyRenewal; fields="__all__"
class InsuranceProductSerializer(serializers.ModelSerializer):
 class Meta: model=InsuranceProduct; fields="__all__"
