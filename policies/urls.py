from django.urls import path
from . import views
from .models import Agent,Claim,ClaimDocument,Commission,InsuranceCompany,InsuranceProduct,Policy,PolicyHolder,PolicyRenewal,PremiumPayment
from .forms import AgentForm,ClaimDocumentForm,ClaimForm,CommissionForm,InsuranceCompanyForm,InsuranceProductForm,PolicyForm,PolicyHolderForm,PolicyRenewalForm,PremiumPaymentForm
urlpatterns=[path("",views.DashboardView.as_view(),name="dashboard"),path("login/",views.PortalLoginView.as_view(),name="login"),path("logout/",views.PortalLogoutView.as_view(),name="logout")]
for model,form,slug in [(Policy,PolicyForm,"policy"),(PolicyHolder,PolicyHolderForm,"policyholder"),(Claim,ClaimForm,"claim"),(ClaimDocument,ClaimDocumentForm,"claimdocument"),(PremiumPayment,PremiumPaymentForm,"premiumpayment"),(Agent,AgentForm,"agent"),(Commission,CommissionForm,"commission"),(PolicyRenewal,PolicyRenewalForm,"policyrenewal"),(InsuranceCompany,InsuranceCompanyForm,"insurancecompany"),(InsuranceProduct,InsuranceProductForm,"insuranceproduct")]:
 for name,view in views.crud(model,form,slug):
  if name.endswith("_list"):urlpatterns.append(path(f"{slug}/",view.as_view(),name=name))
  elif name.endswith("_create"):urlpatterns.append(path(f"{slug}/new/",view.as_view(),name=name))
  elif name.endswith("_detail"):urlpatterns.append(path(f"{slug}/<int:pk>/",view.as_view(),name=name))
  elif name.endswith("_update"):urlpatterns.append(path(f"{slug}/<int:pk>/edit/",view.as_view(),name=name))
  else:urlpatterns.append(path(f"{slug}/<int:pk>/delete/",view.as_view(),name=name))
urlpatterns += [path("claims/<int:pk>/review/",views.ClaimReview.as_view(),name="claim_review"),path("renewals/<int:pk>/record/",views.RenewPolicy.as_view(),name="renewal_record"),path("reports/<str:dataset>/<str:kind>/",views.Report.as_view(),name="report"),path("reports/<str:kind>/",views.Report.as_view(),{"dataset":"policies"},name="policy_report")]
