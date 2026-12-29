from django import forms
from .models import Company, Employee, OfferLetter, InternshipCertificate, Payslip

class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = [
            'name', 'short_name', 'cin', 'address', 'email', 'phone', 
            'authorized_signatory', 'signatory_title', 'logo_image', 'signature_image', 'signature_text'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Full Legal Name'}),
            'short_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. LLMNEXTGEN2AI'}),
            'cin': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. U62013KA2024PTC188274'}),
            'address': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3, 'placeholder': 'Registered Office Address'}),
            'email': forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'email@company.com'}),
            'phone': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Contact Number'}),
            'authorized_signatory': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Priyanka Pandey'}),
            'signatory_title': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Director'}),
            'logo_image': forms.ClearableFileInput(attrs={'class': 'form-input', 'accept': 'image/*'}),
            'signature_image': forms.ClearableFileInput(attrs={'class': 'form-input', 'accept': 'image/*'}),
            'signature_text': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Fallback text signature if no image uploaded'}),
        }

class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ['name', 'employee_id', 'designation', 'email', 'bank_account_no', 'date_of_joining']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Full Name'}),
            'employee_id': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. LLM0010'}),
            'designation': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. DATA ENGINEER'}),
            'email': forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'email@company.com'}),
            'bank_account_no': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Bank Account Number'}),
            'date_of_joining': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
        }

class OfferLetterForm(forms.ModelForm):
    class Meta:
        model = OfferLetter
        fields = [
            'offer_type', 'company', 'employee', 'letter_date', 'start_date', 
            'monthly_basic', 'monthly_pt', 
            'probation_months', 'service_agreement_months', 'training_reimbursement_months'
        ]
        widgets = {
            'offer_type': forms.Select(attrs={'class': 'form-select', 'id': 'id_offer_type'}),
            'company': forms.Select(attrs={'class': 'form-select'}),
            'employee': forms.Select(attrs={'class': 'form-select'}),
            'letter_date': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
            'start_date': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
            'monthly_basic': forms.NumberInput(attrs={'class': 'form-input', 'placeholder': 'Basic Salary/Month'}),
            'monthly_pt': forms.NumberInput(attrs={'class': 'form-input', 'placeholder': 'PT/Month (usually 200)'}),
            'probation_months': forms.NumberInput(attrs={'class': 'form-input'}),
            'service_agreement_months': forms.NumberInput(attrs={'class': 'form-input'}),
            'training_reimbursement_months': forms.NumberInput(attrs={'class': 'form-input'}),
        }

class InternshipCertificateForm(forms.ModelForm):
    class Meta:
        model = InternshipCertificate
        fields = ['company', 'intern_name', 'domain', 'start_date', 'end_date', 'tasks_completed', 'issue_date']
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'intern_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Intern Name'}),
            'domain': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Data Engineer'}),
            'start_date': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
            'tasks_completed': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3, 'placeholder': 'e.g. data collection, cleaning, exploratory data engineering, report generation...'}),
            'issue_date': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
        }

class PayslipForm(forms.ModelForm):
    class Meta:
        model = Payslip
        fields = [
            'company', 'employee', 'pay_period_month', 'pay_period_year', 'pay_date', 
            'paid_days', 'lop_days', 'basic_salary', 'hra', 'professional_tax',
            'ytd_basic', 'ytd_hra', 'ytd_pt'
        ]
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select', 'id': 'id_company'}),
            'employee': forms.Select(attrs={'class': 'form-select', 'id': 'id_employee'}),
            'pay_period_month': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. September'}),
            'pay_period_year': forms.NumberInput(attrs={'class': 'form-input', 'placeholder': 'e.g. 2025'}),
            'pay_date': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
            'paid_days': forms.NumberInput(attrs={'class': 'form-input'}),
            'lop_days': forms.NumberInput(attrs={'class': 'form-input'}),
            'basic_salary': forms.NumberInput(attrs={'class': 'form-input', 'id': 'id_basic_salary'}),
            'hra': forms.NumberInput(attrs={'class': 'form-input', 'id': 'id_hra'}),
            'professional_tax': forms.NumberInput(attrs={'class': 'form-input', 'id': 'id_professional_tax'}),
            'ytd_basic': forms.NumberInput(attrs={'class': 'form-input', 'id': 'id_ytd_basic'}),
            'ytd_hra': forms.NumberInput(attrs={'class': 'form-input', 'id': 'id_ytd_hra'}),
            'ytd_pt': forms.NumberInput(attrs={'class': 'form-input', 'id': 'id_ytd_pt'}),
        }
