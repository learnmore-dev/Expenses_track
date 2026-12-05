from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Company, Employee, OfferLetter, InternshipCertificate, Payslip
from .forms import CompanyForm, EmployeeForm, OfferLetterForm, InternshipCertificateForm, PayslipForm
from .utils import num2words_indian, format_indian_currency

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
    if request.method == 'POST':
        form = OfferLetterForm(request.POST)
        if form.is_valid():
            offer = form.save()
            messages.success(request, "Offer letter generated successfully!")
            return redirect('offer_letter_detail', pk=offer.pk)
    else:
        form = OfferLetterForm()
    return render(request, 'documents/offer_letter_form.html', {'form': form, 'action': 'Generate'})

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
    if request.method == 'POST':
        form = InternshipCertificateForm(request.POST)
        if form.is_valid():
            internship = form.save()
            messages.success(request, "Internship certificate generated successfully!")
            return redirect('internship_detail', pk=internship.pk)
    else:
        form = InternshipCertificateForm()
    return render(request, 'documents/internship_form.html', {'form': form, 'action': 'Generate'})

@login_required
def internship_detail(request, pk):
    internship = get_object_or_404(InternshipCertificate, pk=pk)
    
    # Task processing: split comma-separated tasks into a list for neat display
    tasks = [t.strip() for t in internship.tasks_completed.split(',') if t.strip()]
    
    context = {
        'internship': internship,
        'tasks': tasks,
    }
    return render(request, 'documents/internship_print.html', context)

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
        form = PayslipForm()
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
