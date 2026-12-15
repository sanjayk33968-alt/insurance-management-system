import json
import uuid
from datetime import timedelta
from decimal import Decimal
from io import BytesIO
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView,LogoutView
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q,Count,Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404,redirect,render
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView,DeleteView,DetailView,ListView,TemplateView,UpdateView
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate,Table,TableStyle,Paragraph,Spacer
from . import models
from .forms import *
from .access import account_role,can_change,can_create,scoped_queryset
class DashboardView(LoginRequiredMixin,TemplateView):
 template_name="policies/dashboard.html"
 def get_context_data(self,**kwargs):
  c=super().get_context_data(**kwargs)
  user=self.request.user; role=account_role(user)
  policies=scoped_queryset(models.Policy,user); claims=scoped_queryset(models.Claim,user)
  payments=scoped_queryset(models.PremiumPayment,user)
  customers=policies.values("customer_id").distinct().count()
  agents=scoped_queryset(models.Agent,user).filter(is_active=True)
  c["account_role"]=role
  today=timezone.localdate()
  active_policies=policies.filter(status="active")
  open_claims=claims.filter(status__in=["pending","under_review"])
  paid_premiums=payments.filter(status="paid").aggregate(v=Sum("amount"))["v"] or Decimal("0")
  if role=="staff":
   c["stats"]=[("Policies",policies.count(),False),("Active policies",active_policies.count(),False),("Claims pending",open_claims.count(),False),("Customers",policies.values("customer_id").distinct().count(),False),("Agents",agents.count(),False),("Premiums collected",paid_premiums,True)]
  elif role=="agent":
   my_commissions=scoped_queryset(models.Commission,user).filter(is_paid=False)
   commission_due=my_commissions.aggregate(v=Sum("amount"))["v"] or Decimal("0")
   premium_due=active_policies.filter(next_due_date__lte=today+timedelta(days=30)).count()
   c["stats"]=[("Assigned policies",policies.count(),False),("Active policies",active_policies.count(),False),("Customers",customers,False),("Claims to follow up",open_claims.count(),False),("Premiums due soon",premium_due,False),("Unpaid commission",commission_due,True)]
  else:
   upcoming_renewals=scoped_queryset(models.PolicyRenewal,user).filter(is_renewed=False,renewal_date__gte=today,renewal_date__lte=today+timedelta(days=60)).count()
   payments_due=payments.filter(status__in=["pending","overdue"]).count()
   c["stats"]=[("My policies",policies.count(),False),("Active cover",active_policies.count(),False),("Open claims",open_claims.count(),False),("Payments due",payments_due,False),("Renewals in 60 days",upcoming_renewals,False),("Premiums paid",paid_premiums,True)]
  rows=policies.values("policy_type").annotate(total=Count("id")).order_by("policy_type")
  c["chart_labels"]=json.dumps([dict(models.POLICY_TYPES).get(x["policy_type"],x["policy_type"]) for x in rows]); c["chart_values"]=json.dumps([x["total"] for x in rows])
  if role=="staff":
   agent_rows=models.Agent.objects.filter(is_active=True)
  elif role=="agent":
   agent_rows=models.Agent.objects.filter(user=user,is_active=True)
  else:
   agent_rows=models.Agent.objects.filter(user__sold_policies__customer=user,is_active=True).distinct()
  c["agent_stats"]=agent_rows.select_related("user").annotate(policies_sold=Count("user__sold_policies",filter=Q(user__sold_policies__in=policies)),premium_total=Sum("user__sold_policies__premium_amount",filter=Q(user__sold_policies__in=policies)))
  c["recent_claims"]=claims.select_related("policy","customer")[:5]
  c["due_policies"]=active_policies.filter(next_due_date__lte=today+timedelta(days=30)).order_by("next_due_date")[:5]
  return c
class PortalLoginView(LoginView):
 template_name="policies/login.html"
 redirect_authenticated_user=True
 account_type=None
 def form_valid(self,form):
  if self.account_type and account_role(form.get_user())!=self.account_type:
   form.add_error(None,"This account does not belong to the selected sign-in portal.")
   return self.form_invalid(form)
  return super().form_valid(form)
 def get_context_data(self,**kwargs):
  c=super().get_context_data(**kwargs);c["login_role"]=self.account_type;return c
class PortalLogoutView(LogoutView): next_page="/login/"
class SignUpView(View):
 template_name="policies/signup.html"
 account_type=None
 def make_form(self,data=None):
  form=SignUpForm(data)
  if self.account_type in {"customer","agent"}:
   label=dict(SignUpForm.ACCOUNT_TYPES)[self.account_type]
   form.fields["account_type"].choices=[(self.account_type,label)]
   form.fields["account_type"].initial=self.account_type
   form.fields["account_type"].widget=forms.HiddenInput()
  return form
 def get(self,request):
  if request.user.is_authenticated:return redirect("dashboard")
  return render(request,self.template_name,{"form":self.make_form(),"signup_role":self.account_type})
 def post(self,request):
  if request.user.is_authenticated:return redirect("dashboard")
  form=self.make_form(request.POST)
  if form.is_valid():
   with transaction.atomic(): user=form.save()
   from django.contrib.auth import login
   login(request,user)
   messages.success(request,"Your account is ready.")
   return redirect("dashboard")
  return render(request,self.template_name,{"form":form,"signup_role":self.account_type})
class ListPage(LoginRequiredMixin,ListView):
 template_name="policies/object_list.html"; paginate_by=20
 def get_queryset(self):
  qs=scoped_queryset(self.model,self.request.user); term=self.request.GET.get("q","").strip()
  if term:
   from functools import reduce
   from operator import or_
   fields=[f.name for f in self.model._meta.fields if f.get_internal_type() in ("CharField","TextField","EmailField")]
   lookups=[Q(**{field+"__icontains":term}) for field in fields]
   if self.model is models.Policy: lookups += [Q(customer__username__icontains=term),Q(company__name__icontains=term)]
   if self.model is models.PolicyHolder: lookups += [Q(user__username__icontains=term),Q(policy__policy_number__icontains=term)]
   if self.model is models.Claim: lookups += [Q(policy__policy_number__icontains=term),Q(customer__username__icontains=term)]
   if self.model is models.ClaimDocument: lookups += [Q(claim__claim_number__icontains=term)]
   if self.model is models.PremiumPayment: lookups += [Q(policy__policy_number__icontains=term),Q(policy__customer__username__icontains=term)]
   if self.model is models.Agent: lookups += [Q(user__username__icontains=term),Q(company__name__icontains=term)]
   if self.model is models.Commission: lookups += [Q(agent__user__username__icontains=term),Q(agent__agent_code__icontains=term),Q(policy__policy_number__icontains=term)]
   if self.model is models.PolicyRenewal: lookups += [Q(policy__policy_number__icontains=term)]
   if self.model is models.InsuranceProduct: lookups += [Q(company__name__icontains=term)]
   if lookups: qs=qs.filter(reduce(or_,lookups))
  filter_config={
   models.Policy:("status",models.POLICY_STATUS,"Status"),
   models.Claim:("status",models.CLAIM_STATUS,"Status"),
   models.PremiumPayment:("status",models.PremiumPayment.PAYMENT_STATUS,"Status"),
   models.Agent:("is_active",[("1","Active"),("0","Inactive")],"Agent status"),
   models.Commission:("is_paid",[("1","Paid"),("0","Unpaid")],"Payment status"),
   models.PolicyRenewal:("is_renewed",[("1","Renewed"),("0","Pending")],"Renewal status"),
   models.InsuranceCompany:("is_active",[("1","Active"),("0","Inactive")],"Company status"),
   models.InsuranceProduct:("is_active",[("1","Active"),("0","Inactive")],"Product status"),
  }
  config=filter_config.get(self.model)
  selected=self.request.GET.get("filter","")
  if config and selected in {value for value,_label in config[1]}:
   value=selected if config[0]=="status" else selected=="1"
   qs=qs.filter(**{config[0]:value})
  type_field="policy_type" if self.model is models.Policy else "type" if self.model is models.InsuranceProduct else None
  selected_type=self.request.GET.get("type","")
  if type_field and selected_type in {value for value,_label in models.POLICY_TYPES}:qs=qs.filter(**{type_field:selected_type})
  return qs
 def get_context_data(self,**kwargs):
  c=super().get_context_data(**kwargs)
  c["section"]=self.model._meta.verbose_name_plural.title();c["slug"]=self.model._meta.model_name
  c["can_create"]=can_create(self.request.user,self.model)
  filter_config={
   models.Policy:("status",models.POLICY_STATUS,"Status"),models.Claim:("status",models.CLAIM_STATUS,"Status"),
   models.PremiumPayment:("status",models.PremiumPayment.PAYMENT_STATUS,"Status"),
   models.Agent:("is_active",[("1","Active"),("0","Inactive")],"Agent status"),
   models.Commission:("is_paid",[("1","Paid"),("0","Unpaid")],"Payment status"),
   models.PolicyRenewal:("is_renewed",[("1","Renewed"),("0","Pending")],"Renewal status"),
   models.InsuranceCompany:("is_active",[("1","Active"),("0","Inactive")],"Company status"),
   models.InsuranceProduct:("is_active",[("1","Active"),("0","Inactive")],"Product status"),
  }
  config=filter_config.get(self.model)
  c["filter_options"]=config[1] if config else []
  c["filter_label"]=config[2] if config else "Status"
  c["selected_filter"]=self.request.GET.get("filter","")
  c["type_options"]=models.POLICY_TYPES if self.model in (models.Policy,models.InsuranceProduct) else []
  c["selected_type"]=self.request.GET.get("type","")
  column_sets={
   models.Policy:[("Policy",lambda o:o.policy_number),("Type",lambda o:o.get_policy_type_display()),("Customer",lambda o:o.customer.get_full_name() or o.customer.username),("Company",lambda o:o.company.name),("Premium",lambda o:o.premium_amount),("Next due",lambda o:o.next_due_date),("Status",lambda o:o.get_status_display())],
   models.PolicyHolder:[("Policyholder",lambda o:str(o)),("Policy",lambda o:o.policy.policy_number),("Email",lambda o:o.email),("Phone",lambda o:o.phone)],
   models.Claim:[("Claim",lambda o:o.claim_number),("Policy",lambda o:o.policy.policy_number),("Customer",lambda o:o.customer.username),("Incident",lambda o:o.incident_date),("Amount",lambda o:o.claim_amount),("Approved",lambda o:o.approved_amount),("Status",lambda o:o.get_status_display())],
   models.ClaimDocument:[("Document",lambda o:o.document_type),("Claim",lambda o:o.claim.claim_number),("Uploaded",lambda o:o.uploaded_at.date())],
   models.PremiumPayment:[("Policy",lambda o:o.policy.policy_number),("Payment date",lambda o:o.payment_date),("Amount",lambda o:o.amount),("Method",lambda o:o.get_payment_method_display()),("Reference",lambda o:o.transaction_id or o.receipt_number or "—"),("Status",lambda o:o.get_status_display())],
   models.Agent:[("Agent",lambda o:o.agent_code),("Name",lambda o:o.user.get_full_name() or o.user.username),("Company",lambda o:o.company.name),("Commission rate",lambda o:f"{o.commission_rate}%"),("Status",lambda o:"Active" if o.is_active else "Inactive")],
   models.Commission:[("Agent",lambda o:o.agent.agent_code),("Policy",lambda o:o.policy.policy_number),("Rate",lambda o:f"{o.rate}%"),("Amount",lambda o:o.amount),("Status",lambda o:"Paid" if o.is_paid else "Unpaid")],
   models.PolicyRenewal:[("Policy",lambda o:o.policy.policy_number),("Renewal date",lambda o:o.renewal_date),("Old premium",lambda o:o.old_premium),("New premium",lambda o:o.new_premium),("Status",lambda o:"Renewed" if o.is_renewed else "Pending")],
   models.InsuranceCompany:[("Company",lambda o:o.name),("Code",lambda o:o.code),("Email",lambda o:o.email),("Status",lambda o:"Active" if o.is_active else "Inactive")],
   models.InsuranceProduct:[("Product",lambda o:o.name),("Type",lambda o:o.get_type_display()),("Company",lambda o:o.company.name),("Premium rate",lambda o:f"{o.premium_rate}%"),("Status",lambda o:"Active" if o.is_active else "Inactive")],
  }
  columns=column_sets.get(self.model,[("Record",str)])
  c["columns"]=[label for label,_getter in columns]
  c["table_rows"]=[{"object":item,"cells":[getter(item) for _label,getter in columns]} for item in c["object_list"]]
  return c
class DetailPage(LoginRequiredMixin,DetailView):
 template_name="policies/object_detail.html"
 def get_queryset(self): return scoped_queryset(self.model,self.request.user)
 def get_context_data(self,**kwargs):
  c=super().get_context_data(**kwargs)
  c["detail_fields"]=[(f.verbose_name.title(),getattr(self.object,f.name)) for f in self.object._meta.fields if f.name!="id"]
  if isinstance(self.object,models.Policy):c["policy_status_choices"]=models.POLICY_STATUS
  return c
class CreatePage(LoginRequiredMixin,CreateView):
 template_name="policies/object_form.html"
 def dispatch(self,request,*args,**kwargs):
  if not request.user.is_authenticated:return self.handle_no_permission()
  if not can_create(request.user,self.model):raise PermissionDenied
  return super().dispatch(request,*args,**kwargs)
 def get_form_class(self):
  if not self.request.user.is_staff and self.model is models.Claim:return CustomerClaimForm
  if not self.request.user.is_staff and self.model is models.ClaimDocument:return CustomerClaimDocumentForm
  return super().get_form_class()
 def get_form_kwargs(self):
  kwargs=super().get_form_kwargs()
  if not self.request.user.is_staff and self.model in (models.Claim,models.ClaimDocument):kwargs["user"]=self.request.user
  return kwargs
 def get_context_data(self,**kwargs):
  c=super().get_context_data(**kwargs)
  c["slug"]=self.model._meta.model_name;c["section"]=self.model._meta.verbose_name.title()
  if self.model is models.Claim:c["has_selectable_policies"]=self.request.user.is_staff or c["form"].fields["policy"].queryset.exists()
  if self.model is models.ClaimDocument:c["has_selectable_claims"]=self.request.user.is_staff or c["form"].fields["claim"].queryset.exists()
  return c
 def get_success_url(self): return f"/{self.model._meta.model_name}/{self.object.pk}/"
 def get_context_data(self,**kwargs):
  c=super().get_context_data(**kwargs);c["slug"]=self.model._meta.model_name;c["section"]=self.model._meta.verbose_name.title();return c
 def form_valid(self,form):
  if not self.request.user.is_staff and self.model is models.Claim:
   form.instance.customer=self.request.user
   form.instance.claim_number="CLM-"+uuid.uuid4().hex[:10].upper()
   form.instance.status="pending"
  messages.success(self.request,"Record saved."); return super().form_valid(form)
class UpdatePage(LoginRequiredMixin,UpdateView):
 template_name="policies/object_form.html"
 def dispatch(self,request,*args,**kwargs):
  if not request.user.is_authenticated:return self.handle_no_permission()
  if not can_change(request.user,self.model):raise PermissionDenied
  return super().dispatch(request,*args,**kwargs)
 def get_queryset(self): return scoped_queryset(self.model,self.request.user)
 def get_success_url(self): return f"/{self.model._meta.model_name}/{self.object.pk}/"
 def get_context_data(self,**kwargs):
  c=super().get_context_data(**kwargs);c["slug"]=self.model._meta.model_name;c["section"]=self.model._meta.verbose_name.title();return c
 def form_valid(self,form): messages.success(self.request,"Record updated."); return super().form_valid(form)
class DeletePage(LoginRequiredMixin,DeleteView):
 template_name="policies/object_confirm_delete.html"
 def dispatch(self,request,*args,**kwargs):
  if not request.user.is_authenticated:return self.handle_no_permission()
  if not can_change(request.user,self.model):raise PermissionDenied
  return super().dispatch(request,*args,**kwargs)
 def get_queryset(self): return scoped_queryset(self.model,self.request.user)
 def get_success_url(self):return f"/{self.model._meta.model_name}/"
 def get_context_data(self,**kwargs):
  c=super().get_context_data(**kwargs);c["slug"]=self.model._meta.model_name;return c
def crud(model,form,slug):
 return [(slug+"_list",type(slug+"List",(ListPage,),{"model":model,"ordering":"-pk"})),(slug+"_detail",type(slug+"Detail",(DetailPage,),{"model":model})),(slug+"_create",type(slug+"Create",(CreatePage,),{"model":model,"form_class":form})),(slug+"_update",type(slug+"Update",(UpdatePage,),{"model":model,"form_class":form})),(slug+"_delete",type(slug+"Delete",(DeletePage,),{"model":model}))]
class ClaimReview(LoginRequiredMixin,View):
 def post(self,request,pk):
  x=get_object_or_404(models.Claim,pk=pk)
  if not request.user.is_staff: messages.error(request,"Staff access required."); return redirect("claim_detail",pk=pk)
  action=request.POST.get("action")
  if action=="pay":
   if x.status!="approved" or x.approved_amount<=0:messages.error(request,"Only an approved claim with a positive approved amount can be marked paid.");return redirect("claim_detail",pk=pk)
   x.status="paid";x.payment_date=timezone.localdate();x.payment_reference=request.POST.get("payment_reference","").strip();x.save(update_fields=["status","payment_date","payment_reference","updated_at"]);messages.success(request,"Claim payment recorded.");return redirect("claim_detail",pk=pk)
  if action not in ("approve","reject","under_review"): messages.error(request,"Invalid review action."); return redirect("claim_detail",pk=pk)
  if x.status not in ("pending","under_review"):messages.error(request,"This claim has already been finalized.");return redirect("claim_detail",pk=pk)
  x.status={"approve":"approved","reject":"rejected","under_review":"under_review"}[action]; x.reviewed_by=request.user; x.review_notes=request.POST.get("review_notes","")
  if action=="approve":
   try: x.approved_amount=Decimal(request.POST.get("approved_amount") or x.claim_amount)
   except Exception: messages.error(request,"Enter a valid approved amount."); return redirect("claim_detail",pk=pk)
   if x.approved_amount<0 or x.approved_amount>x.claim_amount: messages.error(request,"Approved amount exceeds claim."); return redirect("claim_detail",pk=pk)
  x.save(); messages.success(request,"Claim review saved."); return redirect("claim_detail",pk=pk)
class RenewPolicy(LoginRequiredMixin,View):
 def post(self,request,pk):
  if not request.user.is_staff:raise PermissionDenied
  r=get_object_or_404(models.PolicyRenewal,pk=pk)
  if not r.is_renewed:
   r.is_renewed=True; r.renewed_at=timezone.now(); r.save()
   p=r.policy; p.premium_amount=r.new_premium; p.start_date=r.renewal_date; p.end_date=r.renewal_date+timedelta(days=365); p.next_due_date=r.renewal_date; p.status="active"; p.save()
  messages.success(request,"Renewal recorded."); return redirect("policyrenewal_detail",pk=pk)
class PolicyStatusAction(LoginRequiredMixin,View):
 def post(self,request,pk):
  if not request.user.is_staff:raise PermissionDenied
  policy=get_object_or_404(models.Policy,pk=pk)
  status=request.POST.get("status")
  if status not in dict(models.POLICY_STATUS):messages.error(request,"Choose a valid policy status.")
  else:
   policy.status=status;policy.save(update_fields=["status","updated_at"]);messages.success(request,"Policy status updated.")
  return redirect("policy_detail",pk=pk)
class PremiumPaymentAction(LoginRequiredMixin,View):
 def post(self,request,pk):
  if not request.user.is_staff:raise PermissionDenied
  payment=get_object_or_404(models.PremiumPayment,pk=pk)
  action=request.POST.get("action")
  if action=="mark_paid" and payment.status in ("pending","overdue"):
   payment.status="paid";payment.payment_date=timezone.localdate()
   payment.transaction_id=request.POST.get("transaction_id","").strip() or payment.transaction_id
   payment.receipt_number=request.POST.get("receipt_number","").strip() or payment.receipt_number
   payment.save(update_fields=["status","payment_date","transaction_id","receipt_number","updated_at"]);messages.success(request,"Premium payment marked as paid.")
  elif action=="mark_overdue" and payment.status=="pending" and payment.policy.next_due_date<timezone.localdate():
   payment.status="overdue";payment.save(update_fields=["status","updated_at"]);messages.success(request,"Premium payment marked overdue.")
  elif action=="cancel" and payment.status=="pending":
   payment.status="cancelled";payment.save(update_fields=["status","updated_at"]);messages.success(request,"Pending premium payment cancelled.")
  else:messages.error(request,"That payment status change is not allowed.")
  return redirect("premiumpayment_detail",pk=pk)
class Report(LoginRequiredMixin,View):
 def get(self,request,dataset,kind):
  if not request.user.is_staff:raise PermissionDenied
  datasets={
   "policies":("Policies",["Policy","Type","Customer","Company","Premium","Sum insured","Status","Next due"],[[p.policy_number,p.get_policy_type_display(),p.customer.username,p.company.name,p.premium_amount,p.sum_insured,p.get_status_display(),p.next_due_date] for p in models.Policy.objects.select_related("customer","company")]),
   "claims":("Claims",["Claim","Policy","Customer","Incident date","Claim amount","Approved amount","Status","Payment date"],[[x.claim_number,x.policy.policy_number,x.customer.username,x.incident_date,x.claim_amount,x.approved_amount,x.get_status_display(),x.payment_date or ""] for x in models.Claim.objects.select_related("policy","customer")]),
   "payments":("Premium payments",["Policy","Payment date","Amount","Method","Status","Transaction"],[[x.policy.policy_number,x.payment_date,x.amount,x.get_payment_method_display(),x.get_status_display(),x.transaction_id] for x in models.PremiumPayment.objects.select_related("policy")]),
   "commissions":("Agent commissions",["Agent","Agent name","Policy","Rate","Amount","Paid","Paid date","Reference"],[[x.agent.agent_code,x.agent.user.username,x.policy.policy_number,x.rate,x.amount,"Yes" if x.is_paid else "No",x.paid_date or "",x.payment_reference] for x in models.Commission.objects.select_related("agent__user","policy")]),
   "agents":("Agent performance",["Agent","Name","Policies sold","Premium volume","Commission total","Unpaid commission"],[[a.agent_code,a.user.username,a.policy_count,a.premium_volume or 0,a.commission_total or 0,a.unpaid_commission or 0] for a in models.Agent.objects.select_related("user").annotate(policy_count=Count("user__sold_policies",distinct=True),premium_volume=Sum("user__sold_policies__premium_amount"),commission_total=Sum("commissions__amount"),unpaid_commission=Sum("commissions__amount",filter=Q(commissions__is_paid=False)))]),
   "renewals":("Policy renewals",["Policy","Customer","Renewal date","Old premium","New premium","Renewed"],[[x.policy.policy_number,x.policy.customer.username,x.renewal_date,x.old_premium,x.new_premium,"Yes" if x.is_renewed else "No"] for x in models.PolicyRenewal.objects.select_related("policy__customer")]),
  }
  if dataset not in datasets or kind not in {"pdf","xlsx"}: return HttpResponse("Unknown report",status=404)
  title,headers,rows=datasets[dataset]
  if kind=="xlsx":
   book=Workbook(); sheet=book.active; sheet.title=title[:31]; sheet.append(headers)
   for row in rows: sheet.append([str(value) if value is not None else "" for value in row])
   sheet.freeze_panes="A2"; sheet.auto_filter.ref=sheet.dimensions; stream=BytesIO(); book.save(stream)
   response=HttpResponse(stream.getvalue(),content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
   response["Content-Disposition"]=f'attachment; filename="{dataset}-report.xlsx"'; return response
  styles=getSampleStyleSheet(); table_rows=[[Paragraph(str(v),styles["BodyText"]) for v in headers]]
  table_rows += [[Paragraph(str(v or ""),styles["BodyText"]) for v in row] for row in rows]
  table=Table(table_rows,repeatRows=1); table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#173f35")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.3,colors.grey),("FONTSIZE",(0,0),(-1,-1),7)]))
  stream=BytesIO(); SimpleDocTemplate(stream,pagesize=letter).build([Paragraph(title+" Report",styles["Title"]),Spacer(1,12),table])
  response=HttpResponse(stream.getvalue(),content_type="application/pdf"); response["Content-Disposition"]=f'attachment; filename="{dataset}-report.pdf"'; return response
