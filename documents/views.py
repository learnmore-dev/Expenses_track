from django.conf import settings
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
import re
import socket
from Assets.models import Student as PlacementStudent
from .models import Company, Employee, OfferLetter, InternshipCertificate, Payslip
from .forms import CompanyForm, EmployeeForm, OfferLetterForm, InternshipCertificateForm, PayslipForm
from .utils import num2words_indian, format_indian_currency, generate_qr_data_uri


def _match_docgen_company(raw_name):
    companies = Company.objects.all().order_by('id')
    if not companies.exists():
        return None
    if raw_name:
        cleaned = raw_name.strip()
        exact = companies.filter(Q(short_name__iexact=cleaned) | Q(name__iexact=cleaned)).first()
        if exact:
            return exact
        partial = companies.filter(Q(short_name__icontains=cleaned) | Q(name__icontains=cleaned)).first()
        if partial:
            return partial
        upper = cleaned.upper()
        if 'NEXTGEN' in upper:
            hit = companies.filter(short_name__icontains='NEXTGEN').first()
            if hit:
                return hit
        if 'LEARN' in upper or 'EDU' in upper:
            hit = companies.filter(short_name__icontains='EDU').first() or companies.filter(name__icontains='LEARN').first()
            if hit:
                return hit
    return companies.first()


def _next_docgen_employee_id():
    max_num = 20
    for emp_id in Employee.objects.values_list('employee_id', flat=True):
        m = re.search(r'(\d+)$', emp_id or '')
        if m:
            max_num = max(max_num, int(m.group(1)))
    candidate = f"LLM{max_num + 1:04d}"
    while Employee.objects.filter(employee_id=candidate).exists():
        max_num += 1
        candidate = f"LLM{max_num + 1:04d}"
    return candidate


def _resolve_candidate_prefill(request):
    src = request.GET if request.method == 'GET' else request.POST
    student_id = (src.get('student_id') or '').strip()
    name = (src.get('name') or '').strip()
    email = (src.get('email') or '').strip()
    domain = (src.get('domain') or src.get('course') or '').strip()
    company_name = (src.get('company') or '').strip()

    if student_id.isdigit():
        stu = PlacementStudent.objects.select_related('company').filter(id=int(student_id)).first()
        if stu:
            name = name or (stu.shortlisted_candidate_name or '').strip()
            email = email or (stu.email_id or '').strip()
            domain = domain or (stu.course_undergone_in_learnmore_technologies or '').strip()
            if not company_name and stu.company:
                company_name = stu.company.name

    matched_company = _match_docgen_company(company_name)
    employee_id_param = (src.get('employee_id') or '').strip()
    matched_employee = None
    if employee_id_param.isdigit():
        matched_employee = Employee.objects.filter(pk=int(employee_id_param)).first()
        if matched_employee:
            name = name or matched_employee.name
            email = email or (matched_employee.email or '')
            domain = domain or (matched_employee.designation or '')
    if not matched_employee and email:
        matched_employee = Employee.objects.filter(email__iexact=email).first()
    if not matched_employee and name:
        matched_employee = Employee.objects.filter(name__iexact=name).first()

    has_prefill = bool(student_id or name or matched_employee)
    return {
        'has_prefill': has_prefill,
        'student_id': student_id,
        'name': name,
        'email': email,
        'domain': domain or 'Data Engineer',
        'company': matched_company,
        'employee': matched_employee,
        'suggested_employee_id': _next_docgen_employee_id(),
    }

@login_required
def dashboard(request):
    companies = Company.objects.all()
    employees_count = Employee.objects.count()
    offer_letters_count = OfferLetter.objects.count()
    internships_count = InternshipCertificate.objects.count()
    payslips_count = Payslip.objects.count()
    
    recent_employees = Employee.objects.all().order_by('-id')[:5]
    recent_offers = OfferLetter.objects.all().order_by('-id')[:5]
    recent_internships = InternshipCertificate.objects.all().order_by('-id')[:5]
    recent_payslips = Payslip.objects.all().order_by('-id')[:5]
    placed_students = PlacementStudent.objects.select_related('company').filter(final_round=True).order_by('-id')

    context = {
        'companies': companies,
        'employees_count': employees_count,
        'offer_letters_count': offer_letters_count,
        'internships_count': internships_count,
        'payslips_count': payslips_count,
        'recent_employees': recent_employees,
        'recent_offers': recent_offers,
        'recent_internships': recent_internships,
        'recent_payslips': recent_payslips,
        'placed_students': placed_students,
        'placed_students_count': placed_students.count(),
    }
    return render(request, 'documents/dashboard.html', context)

# Company Views
@login_required
def company_list(request):
    companies = Company.objects.all().order_by('-id')
    return render(request, 'documents/company_list.html', {'companies': companies})

@login_required
def company_create(request):
    if request.method == 'POST':
        form = CompanyForm(request.POST, request.FILES)
        if form.is_valid():
            company = form.save()
            messages.success(request, f"Company {company.name} added successfully!")
            return redirect('company_list')
    else:
        form = CompanyForm()
    return render(request, 'documents/company_form.html', {'form': form, 'action': 'Add'})

@login_required
def company_edit(request, pk):
    company = get_object_or_404(Company, pk=pk)
    if request.method == 'POST':
        form = CompanyForm(request.POST, request.FILES, instance=company)
        if form.is_valid():
            form.save()
            messages.success(request, f"Company {company.name} updated successfully!")
            return redirect('company_list')
    else:
        form = CompanyForm(instance=company)
    return render(request, 'documents/company_form.html', {'form': form, 'action': 'Edit', 'company': company})

@login_required
def company_delete(request, pk):
    company = get_object_or_404(Company, pk=pk)
    if request.method == 'POST':
        company.delete()
        messages.success(request, f"Company {company.name} deleted successfully!")
        return redirect('company_list')
    return render(request, 'documents/confirm_delete.html', {'object': company, 'type': 'Company', 'cancel_url': 'company_list'})

# Employee Views
@login_required
def employee_list(request):
    employees = Employee.objects.all().order_by('-id')
    return render(request, 'documents/employee_list.html', {'employees': employees})

@login_required
def employee_create(request):
    if request.method == 'POST':
        form = EmployeeForm(request.POST)
        if form.is_valid():
            employee = form.save()
            messages.success(request, f"Employee {employee.name} added successfully!")
            return redirect('employee_list')
    else:
        form = EmployeeForm()
    return render(request, 'documents/employee_form.html', {'form': form, 'action': 'Add'})

@login_required
def employee_edit(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    if request.method == 'POST':
        form = EmployeeForm(request.POST, instance=employee)
        if form.is_valid():
            form.save()
            messages.success(request, f"Employee {employee.name} updated successfully!")
            return redirect('employee_list')
    else:
        form = EmployeeForm(instance=employee)
    return render(request, 'documents/employee_form.html', {'form': form, 'action': 'Edit', 'employee': employee})

@login_required
def employee_delete(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    if request.method == 'POST':
        employee.delete()
        messages.success(request, "Employee deleted successfully!")
        return redirect('employee_list')
    return render(request, 'documents/confirm_delete.html', {'object': employee, 'type': 'Employee', 'cancel_url': 'employee_list'})

# Offer Letter Views
@login_required
def offer_letter_list(request):
    offers = OfferLetter.objects.all().order_by('-id')
    return render(request, 'documents/offer_letter_list.html', {'offers': offers})

@login_required
def offer_letter_create(request):
    prefill = _resolve_candidate_prefill(request)

    if request.method == 'POST':
        post_data = request.POST.copy()
        if not post_data.get('employee') and post_data.get('create_candidate_name'):
            cand_name = post_data.get('create_candidate_name', '').strip()
            cand_email = post_data.get('create_candidate_email', '').strip()
            cand_desig = post_data.get('create_candidate_designation', '').strip() or 'Software Engineer'
            cand_emp_id = post_data.get('create_candidate_emp_id', '').strip() or _next_docgen_employee_id()

            emp = None
            if cand_email:
                emp = Employee.objects.filter(email__iexact=cand_email).first()
            if not emp and cand_name:
                emp = Employee.objects.filter(name__iexact=cand_name).first()
            if not emp and cand_name:
                if Employee.objects.filter(employee_id=cand_emp_id).exists():
                    cand_emp_id = _next_docgen_employee_id()
                emp = Employee.objects.create(
                    name=cand_name,
                    employee_id=cand_emp_id,
                    designation=cand_desig,
                    email=cand_email or None,
                    date_of_joining=post_data.get('start_date') or timezone.localdate(),
                )
            if emp:
                post_data['employee'] = str(emp.pk)

        form = OfferLetterForm(post_data)
        if not post_data.get('employee') and not post_data.get('create_candidate_name', '').strip():
            form.fields['employee'].required = True
        if form.is_valid():
            offer = form.save()
            messages.success(request, "Offer letter generated successfully!")
            return redirect('offer_letter_detail', pk=offer.pk)
    else:
        initial = {}
        req_type = (request.GET.get('type') or '').strip().lower()
        if req_type == 'internship':
            initial['offer_type'] = 'INTERNSHIP'
            initial['monthly_basic'] = 10000
            initial['monthly_pt'] = 0
            initial['probation_months'] = 6
            initial['service_agreement_months'] = 12
        elif req_type in ('full_time', 'fulltime', 'full-time'):
            initial['offer_type'] = 'FULL_TIME'
        if prefill['company']:
            initial['company'] = prefill['company'].pk
        if prefill['employee']:
            initial['employee'] = prefill['employee'].pk
        form = OfferLetterForm(initial=initial)
        form.fields['employee'].required = False

    placed_students = PlacementStudent.objects.select_related('company').filter(final_round=True).order_by('-id')
    other_candidates = PlacementStudent.objects.select_related('company').filter(final_round=False).order_by('-id')[:30]

    return render(request, 'documents/offer_letter_form.html', {
        'form': form,
        'action': 'Generate',
        'prefill': prefill,
        'placed_students': placed_students,
        'other_candidates': other_candidates,
    })

@login_required
def offer_letter_detail(request, pk):
    offer = get_object_or_404(OfferLetter, pk=pk)
    
    # Pre-format financial numbers
    annual_ctc_formatted = format_indian_currency(offer.annual_ctc)
    annual_basic_formatted = format_indian_currency(offer.annual_basic)
    annual_pt_formatted = format_indian_currency(offer.annual_pt)
    
    monthly_ctc_formatted = format_indian_currency(offer.monthly_ctc)
    monthly_basic_formatted = format_indian_currency(offer.monthly_basic)
    monthly_pt_formatted = format_indian_currency(offer.monthly_pt)
    
    ctc_words = num2words_indian(offer.annual_ctc)
    basic_words = num2words_indian(offer.annual_basic)
    
    context = {
        'offer': offer,
        'annual_ctc_formatted': annual_ctc_formatted,
        'annual_basic_formatted': annual_basic_formatted,
        'annual_pt_formatted': annual_pt_formatted,
        'monthly_ctc_formatted': monthly_ctc_formatted,
        'monthly_basic_formatted': monthly_basic_formatted,
        'monthly_pt_formatted': monthly_pt_formatted,
        'ctc_words': ctc_words,
        'basic_words': basic_words,
    }
    return render(request, 'documents/offer_letter_print.html', context)

@login_required
def offer_letter_delete(request, pk):
    offer = get_object_or_404(OfferLetter, pk=pk)
    if request.method == 'POST':
        offer.delete()
        messages.success(request, "Offer letter record deleted successfully!")
        return redirect('offer_letter_list')
    return render(request, 'documents/confirm_delete.html', {'object': offer, 'type': 'Offer Letter', 'cancel_url': 'offer_letter_list'})

# Internship Certificate Views
@login_required
def internship_list(request):
    internships = InternshipCertificate.objects.all().order_by('-id')
    return render(request, 'documents/internship_list.html', {'internships': internships})

@login_required
def internship_create(request):
    prefill = _resolve_candidate_prefill(request)

    if request.method == 'POST':
        form = InternshipCertificateForm(request.POST)
        if form.is_valid():
            internship = form.save()
            messages.success(request, "Internship certificate generated successfully!")
            return redirect('internship_detail', pk=internship.pk)
    else:
        initial = {}
        if prefill['has_prefill']:
            if prefill['company']:
                initial['company'] = prefill['company'].pk
            if prefill['name']:
                initial['intern_name'] = prefill['name']
            if prefill['domain']:
                initial['domain'] = prefill['domain']
        form = InternshipCertificateForm(initial=initial)

    placed_students = PlacementStudent.objects.select_related('company').filter(final_round=True).order_by('-id')
    other_candidates = PlacementStudent.objects.select_related('company').filter(final_round=False).order_by('-id')[:30]

    return render(request, 'documents/internship_form.html', {
        'form': form,
        'action': 'Generate',
        'prefill': prefill,
        'placed_students': placed_students,
        'other_candidates': other_candidates,
    })

def _get_lan_ip():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(('10.255.255.255', 1))
        ip = sock.getsockname()[0]
        sock.close()
        if ip and not ip.startswith('127.'):
            return ip
    except OSError:
        pass
    return None


def _build_verify_url(request, code):
    path = reverse('verify_certificate', kwargs={'code': code})
    public_base = getattr(settings, 'PUBLIC_BASE_URL', '').strip().rstrip('/')
    if public_base:
        return f"{public_base}{path}"

    host = request.get_host()
    hostname, sep, port = host.partition(':')
    if hostname.lower() in ('localhost', '127.0.0.1', 'testserver'):
        lan_ip = _get_lan_ip()
        if lan_ip:
            scheme = request.scheme or 'http'
            netloc = f"{lan_ip}:{port}" if port else lan_ip
            return f"{scheme}://{netloc}{path}"
    return request.build_absolute_uri(path)


@login_required
def internship_detail(request, pk):
    internship = get_object_or_404(InternshipCertificate, pk=pk)
    if not internship.verification_code:
        internship.save()

    verify_url = _build_verify_url(request, internship.verification_code)
    qr_data_uri = generate_qr_data_uri(verify_url)

    # Task processing: split comma-separated tasks into a list for neat display
    tasks = [t.strip() for t in internship.tasks_completed.split(',') if t.strip()]
    
    context = {
        'internship': internship,
        'tasks': tasks,
        'verify_url': verify_url,
        'qr_data_uri': qr_data_uri,
    }
    return render(request, 'documents/internship_print.html', context)


def verify_certificate(request, code=None):
    """Public employer verification page for Internship Certificates."""
    lookup_code = (code or request.GET.get('code') or '').strip()
    certificate = None
    tasks = []
    if lookup_code:
        certificate = (
            InternshipCertificate.objects.select_related('company')
            .filter(verification_code__iexact=lookup_code)
            .first()
        )
        if certificate:
            tasks = [t.strip() for t in certificate.tasks_completed.split(',') if t.strip()]

    return render(request, 'documents/verify_certificate.html', {
        'lookup_code': lookup_code,
        'certificate': certificate,
        'tasks': tasks,
        'is_verified': bool(certificate),
        'not_found': bool(lookup_code and not certificate),
    })

@login_required
def internship_delete(request, pk):
    internship = get_object_or_404(InternshipCertificate, pk=pk)
    if request.method == 'POST':
        internship.delete()
        messages.success(request, "Internship record deleted successfully!")
        return redirect('internship_list')
    return render(request, 'documents/confirm_delete.html', {'object': internship, 'type': 'Internship Certificate', 'cancel_url': 'internship_list'})

# Payslip Views
@login_required
def payslip_list(request):
    payslips = Payslip.objects.all().order_by('-id')
    return render(request, 'documents/payslip_list.html', {'payslips': payslips})

@login_required
def payslip_create(request):
    if request.method == 'POST':
        form = PayslipForm(request.POST)
        if form.is_valid():
            payslip = form.save()
            messages.success(request, "Payslip generated successfully!")
            return redirect('payslip_detail', pk=payslip.pk)
    else:
        initial = {}
        emp_param = (request.GET.get('employee_id') or '').strip()
        if emp_param.isdigit():
            emp_obj = Employee.objects.filter(pk=int(emp_param)).first()
            if emp_obj:
                initial['employee'] = emp_obj.pk
        form = PayslipForm(initial=initial)
    return render(request, 'documents/payslip_form.html', {'form': form, 'action': 'Generate'})

@login_required
def payslip_detail(request, pk):
    payslip = get_object_or_404(Payslip, pk=pk)
    
    # Formatting
    basic_formatted = format_indian_currency(payslip.basic_salary)
    hra_formatted = format_indian_currency(payslip.hra)
    gross_formatted = format_indian_currency(payslip.gross_earnings)
    pt_formatted = format_indian_currency(payslip.professional_tax)
    deductions_formatted = format_indian_currency(payslip.total_deductions)
    net_formatted = format_indian_currency(payslip.net_payable)
    
    # YTD Formatting
    ytd_basic_formatted = format_indian_currency(payslip.ytd_basic)
    ytd_hra_formatted = format_indian_currency(payslip.ytd_hra)
    ytd_pt_formatted = format_indian_currency(payslip.ytd_pt)
    
    net_words = num2words_indian(payslip.net_payable)
    
    context = {
        'payslip': payslip,
        'basic_formatted': basic_formatted,
        'hra_formatted': hra_formatted,
        'gross_formatted': gross_formatted,
        'pt_formatted': pt_formatted,
        'deductions_formatted': deductions_formatted,
        'net_formatted': net_formatted,
        'ytd_basic_formatted': ytd_basic_formatted,
        'ytd_hra_formatted': ytd_hra_formatted,
        'ytd_pt_formatted': ytd_pt_formatted,
        'net_words': net_words,
    }
    return render(request, 'documents/payslip_print.html', context)

@login_required
def payslip_delete(request, pk):
    payslip = get_object_or_404(Payslip, pk=pk)
    if request.method == 'POST':
        payslip.delete()
        messages.success(request, "Payslip record deleted successfully!")
        return redirect('payslip_list')
    return render(request, 'documents/confirm_delete.html', {'object': payslip, 'type': 'Payslip', 'cancel_url': 'payslip_list'})
