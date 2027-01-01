import secrets
from django.db import models
from django.utils import timezone

class Company(models.Model):
    name = models.CharField(max_length=255, help_text="Full legal name of the company")
    short_name = models.CharField(max_length=100, help_text="e.g., LLMNEXTGEN2AI or EDULEARNNTECH")
    cin = models.CharField(max_length=50, verbose_name="CIN", help_text="Corporate Identification Number")
    address = models.TextField(help_text="Registered office address")
    email = models.EmailField(help_text="Official email address")
    phone = models.CharField(max_length=50, blank=True, null=True, help_text="Official contact number")
    authorized_signatory = models.CharField(max_length=150, help_text="Name of authorized signatory")
    signatory_title = models.CharField(max_length=100, help_text="Designation of signatory (e.g., Director)")
    logo_image = models.ImageField(upload_to='company_logos/', blank=True, null=True, help_text="Upload company logo (PNG, JPG, SVG)")
    signature_image = models.ImageField(upload_to='company_signatures/', blank=True, null=True, help_text="Upload signature image")
    signature_text = models.CharField(max_length=150, blank=True, null=True, help_text="Fallback signature display name if no image uploaded")

    class Meta:
        verbose_name_plural = "Companies"

    def __str__(self):
        return self.name

    @property
    def is_llm(self):
        short = (self.short_name or '').upper()
        name = (self.name or '').upper()
        return 'LLM' in short or 'NEXTGEN' in short or 'LLM' in name or 'NEXTGEN2AI' in name

    @property
    def theme_key(self):
        return 'llm' if self.is_llm else 'lmt'

    @property
    def logo_url(self):
        if self.logo_image:
            return self.logo_image.url
        if self.is_llm:
            return '/static/images/nextgen2ai_logo.png?v=2'
        return '/static/images/lt_logo.png?v=3'

    @property
    def logo_alt(self):
        if self.logo_image:
            return self.name
        if self.is_llm:
            return 'LLMNextGen2AI'
        return 'Learnmore Technologies'

    @property
    def signature_url(self):
        if self.signature_image:
            return self.signature_image.url
        return None

class Employee(models.Model):
    name = models.CharField(max_length=255)
    employee_id = models.CharField(max_length=50, unique=True, verbose_name="Employee ID")
    designation = models.CharField(max_length=150)
    email = models.EmailField(blank=True, null=True)
    bank_account_no = models.CharField(max_length=50, blank=True, null=True)
    date_of_joining = models.DateField(default=timezone.now)

    def __str__(self):
        return f"{self.name} ({self.employee_id})"

class OfferLetter(models.Model):
    OFFER_TYPE_CHOICES = [
        ('INTERNSHIP', 'Internship Offer Letter'),
        ('FULL_TIME', 'Full-Time Offer Letter'),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="offer_letters")
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="offer_letters")
    offer_type = models.CharField(max_length=20, choices=OFFER_TYPE_CHOICES, default='FULL_TIME')
    letter_date = models.DateField(default=timezone.now)
    start_date = models.DateField(default=timezone.now)
    monthly_basic = models.DecimalField(max_digits=12, decimal_places=2, help_text="Monthly Basic Salary")
    monthly_pt = models.DecimalField(max_digits=10, decimal_places=2, default=200.00, verbose_name="Monthly Professional Tax")
    probation_months = models.IntegerField(default=3)
    service_agreement_months = models.IntegerField(default=6)
    training_reimbursement_months = models.IntegerField(default=2)

    @property
    def monthly_ctc(self):
        return self.monthly_basic + self.monthly_pt

    @property
    def annual_ctc(self):
        return self.monthly_ctc * 12

    @property
    def annual_basic(self):
        return self.monthly_basic * 12

    @property
    def annual_pt(self):
        return self.monthly_pt * 12

    def __str__(self):
        return f"Offer Letter - {self.employee.name} ({self.company.short_name})"

class InternshipCertificate(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="internships")
    intern_name = models.CharField(max_length=255)
    domain = models.CharField(max_length=150, default="Data Engineer")
    start_date = models.DateField()
    end_date = models.DateField()
    tasks_completed = models.TextField(
        default="data collection, cleaning, exploratory data engineering, report generation, and dashboard creation",
        help_text="Comma-separated or bullet list of tasks completed"
    )
    issue_date = models.DateField(default=timezone.now)
    verification_code = models.CharField(
        max_length=32,
        unique=True,
        blank=True,
        help_text="Auto-generated unique reference ID for employer verification"
    )

    @classmethod
    def generate_verification_code(cls, issue_date=None):
        year = (issue_date or timezone.localdate()).year
        for _ in range(20):
            code = f"LMT-INT-{year}-{secrets.token_hex(3).upper()}"
            if not cls.objects.filter(verification_code=code).exists():
                return code
        return f"LMT-INT-{year}-{secrets.token_hex(5).upper()}"

    def save(self, *args, **kwargs):
        if not self.verification_code:
            self.verification_code = self.generate_verification_code(self.issue_date)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Internship Certificate - {self.intern_name} ({self.company.short_name})"

class Payslip(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="payslips")
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="payslips")
    pay_period_month = models.CharField(max_length=20, help_text="e.g., September")
    pay_period_year = models.IntegerField(help_text="e.g., 2025")
    pay_date = models.DateField(default=timezone.now)
    paid_days = models.IntegerField(default=30)
    lop_days = models.IntegerField(default=0)
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2)
    hra = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="HRA")
    professional_tax = models.DecimalField(max_digits=10, decimal_places=2, default=200.00)
    ytd_basic = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="YTD Basic")
    ytd_hra = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="YTD HRA")
    ytd_pt = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="YTD Professional Tax")

    @property
    def gross_earnings(self):
        return self.basic_salary + self.hra

    @property
    def total_deductions(self):
        return self.professional_tax

    @property
    def net_payable(self):
        return self.gross_earnings - self.total_deductions

    def __str__(self):
        return f"Payslip - {self.employee.name} - {self.pay_period_month} {self.pay_period_year}"
