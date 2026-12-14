import json
from datetime import timedelta
from decimal import Decimal
from io import BytesIO
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView,LogoutView
from django.db.models import Q,Count,Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404,redirect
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
class DashboardView(LoginRequiredMixin,TemplateView):
 template_name="policies/dashboard.html"
 def get_context_data(self,**kwargs):
  c=super().get_context_data(**kwargs)
  c["stats"]={"policies":models.Policy.objects.count(),"active_policies":models.Policy.objects.filter(status="active").count(),"claims_pending":models.Claim.objects.filter(status__in=["pending","under_review"]).count(),"customers":models.Policy.objects.values("customer_id").distinct().count(),"agents":models.Agent.objects.filter(is_active=True).count(),"premium_collected":models.PremiumPayment.objects.filter(status="paid").aggregate(v=Sum("amount"))["v"] or Decimal("0")}
  rows=models.Policy.objects.values("policy_type").annotate(total=Count("id")).order_by("policy_type")
  c["chart_labels"]=json.dumps([dict(models.POLICY_TYPES).get(x["policy_type"],x["policy_type"]) for x in rows]); c["chart_values"]=json.dumps([x["total"] for x in rows])
  c["agent_stats"]=models.Agent.objects.filter(is_active=True).select_related("user").annotate(policies_sold=Count("user__sold_policies"),premium_total=Sum("user__sold_policies__premium_amount"))
  c["agent_stats"]=models.Agent.objects.filter(is_active=True).select_related("user").annotate(policies_sold=Count("user__sold_policies"),premium_total=Sum("user__sold_policies__premium_amount"))
  c["recent_claims"]=models.Claim.objects.select_related("policy","customer")[:5]; c["due_policies"]=models.Policy.objects.filter(next_due_date__lte=timezone.localdate()+timedelta(days=30),status="active").order_by("next_due_date")[:5]
  return c
class PortalLoginView(LoginView): template_name="policies/login.html"; redirect_authenticated_user=True
class PortalLogoutView(LogoutView): next_page="/login/"
class ListPage(LoginRequiredMixin,ListView):
 template_name="policies/object_list.html"; paginate_by=20
 def get_queryset(self):
  qs=super().get_queryset(); term=self.request.GET.get("q","").strip()
  if term:
   from functools import reduce
   from operator import or_
   fields=[f.name for f in self.model._meta.fields if f.get_internal_type() in ("CharField","TextField","EmailField")]
   lookups=[Q(**{field+"__icontains":term}) for field in fields]
   if self.model is models.Policy: lookups += [Q(customer__username__icontains=term),Q(company__name__icontains=term)]
   if self.model is models.Claim: lookups += [Q(policy__policy_number__icontains=term),Q(customer__username__icontains=term)]
   if self.model is models.Agent: lookups += [Q(user__username__icontains=term),Q(company__name__icontains=term)]
   if lookups: qs=qs.filter(reduce(or_,lookups))
  status=self.request.GET.get("status")
  if status and any(f.name=="status" for f in self.model._meta.fields): qs=qs.filter(status=status)
  return qs
 def get_context_data(self,**kwargs):
  c=super().get_context_data(**kwargs); c["section"]=self.model._meta.verbose_name_plural.title(); c["slug"]=self.model._meta.model_name; c["has_status"]=any(f.name=="status" for f in self.model._meta.fields); c["has_email"]=any(f.name=="email" for f in self.model._meta.fields); return c
class DetailPage(LoginRequiredMixin,DetailView):
 template_name="policies/object_detail.html"
 def get_context_data(self,**kwargs):
  c=super().get_context_data(**kwargs)
  c["detail_fields"]=[(f.verbose_name.title(),getattr(self.object,f.name)) for f in self.object._meta.fields if f.name!="id"]
  return c
class CreatePage(LoginRequiredMixin,CreateView):
 template_name="policies/object_form.html"
 def get_success_url(self): return "/"
 def form_valid(self,form): messages.success(self.request,"Record saved."); return super().form_valid(form)
class UpdatePage(LoginRequiredMixin,UpdateView):
 template_name="policies/object_form.html"
 def get_success_url(self): return "/"
 def form_valid(self,form): messages.success(self.request,"Record updated."); return super().form_valid(form)
class DeletePage(LoginRequiredMixin,DeleteView): template_name="policies/object_confirm_delete.html"; success_url="/"
def crud(model,form,slug):
 return [(slug+"_list",type(slug+"List",(ListPage,),{"model":model,"ordering":"-pk"})),(slug+"_detail",type(slug+"Detail",(DetailPage,),{"model":model})),(slug+"_create",type(slug+"Create",(CreatePage,),{"model":model,"form_class":form})),(slug+"_update",type(slug+"Update",(UpdatePage,),{"model":model,"form_class":form})),(slug+"_delete",type(slug+"Delete",(DeletePage,),{"model":model}))]
class ClaimReview(LoginRequiredMixin,View):
 def post(self,request,pk):
  x=get_object_or_404(models.Claim,pk=pk)
  if not request.user.is_staff: messages.error(request,"Staff access required."); return redirect("claim_detail",pk=pk)
  action=request.POST.get("action")
  if action not in ("approve","reject","under_review"): messages.error(request,"Invalid review action."); return redirect("claim_detail",pk=pk)
  x.status={"approve":"approved","reject":"rejected","under_review":"under_review"}[action]; x.reviewed_by=request.user; x.review_notes=request.POST.get("review_notes","")
  if action=="approve":
   try: x.approved_amount=Decimal(request.POST.get("approved_amount") or x.claim_amount)
   except Exception: messages.error(request,"Enter a valid approved amount."); return redirect("claim_detail",pk=pk)
   if x.approved_amount<0 or x.approved_amount>x.claim_amount: messages.error(request,"Approved amount exceeds claim."); return redirect("claim_detail",pk=pk)
  x.save(); messages.success(request,"Claim review saved."); return redirect("claim_detail",pk=pk)
class RenewPolicy(LoginRequiredMixin,View):
 def post(self,request,pk):
  r=get_object_or_404(models.PolicyRenewal,pk=pk)
  if not r.is_renewed:
   r.is_renewed=True; r.renewed_at=timezone.now(); r.save()
   p=r.policy; p.premium_amount=r.new_premium; p.start_date=r.renewal_date; p.end_date=r.renewal_date+timedelta(days=365); p.next_due_date=r.renewal_date; p.status="active"; p.save()
  messages.success(request,"Renewal recorded."); return redirect("policyrenewal_detail",pk=pk)
class Report(LoginRequiredMixin,View):
 def get(self,request,dataset,kind):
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
