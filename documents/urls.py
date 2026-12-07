from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='docgen_dashboard'),

    # Company routes
    path('companies/', views.company_list, name='company_list'),
    path('companies/add/', views.company_create, name='company_create'),
    path('companies/<int:pk>/edit/', views.company_edit, name='company_edit'),
    path('companies/<int:pk>/delete/', views.company_delete, name='company_delete'),

    # Employee routes
    path('employees/', views.employee_list, name='employee_list'),
    path('employees/add/', views.employee_create, name='employee_create'),
    path('employees/<int:pk>/edit/', views.employee_edit, name='employee_edit'),
    path('employees/<int:pk>/delete/', views.employee_delete, name='employee_delete'),

    # Offer Letter routes
    path('offer-letters/', views.offer_letter_list, name='offer_letter_list'),
    path('offer-letters/generate/', views.offer_letter_create, name='offer_letter_create'),
    path('offer-letters/<int:pk>/', views.offer_letter_detail, name='offer_letter_detail'),
    path('offer-letters/<int:pk>/delete/', views.offer_letter_delete, name='offer_letter_delete'),

    # Internship Certificate routes
    path('internships/', views.internship_list, name='internship_list'),
    path('internships/generate/', views.internship_create, name='internship_create'),
    path('internships/<int:pk>/', views.internship_detail, name='internship_detail'),
    path('internships/<int:pk>/delete/', views.internship_delete, name='internship_delete'),

    # Public Certificate Verification
    path('verify/', views.verify_certificate, name='verify_certificate_lookup'),
    path('verify/<str:code>/', views.verify_certificate, name='verify_certificate'),

    # Payslip routes
    path('payslips/', views.payslip_list, name='payslip_list'),
    path('payslips/generate/', views.payslip_create, name='payslip_create'),
    path('payslips/<int:pk>/', views.payslip_detail, name='payslip_detail'),
    path('payslips/<int:pk>/delete/', views.payslip_delete, name='payslip_delete'),
]
