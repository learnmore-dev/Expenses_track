from django.contrib import admin
from .models import Company, Employee, OfferLetter, InternshipCertificate, Payslip

admin.site.register(Company)
admin.site.register(Employee)
admin.site.register(OfferLetter)
admin.site.register(InternshipCertificate)
admin.site.register(Payslip)

