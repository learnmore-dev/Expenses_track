from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Company, Employee, OfferLetter


class OfferLetterTypeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='admin1', password='Password123!', is_superuser=True)
        self.company = Company.objects.create(
            name='LearnMore Technologies Pvt Ltd',
            short_name='LMT',
            cin='U62013KA2024PTC188274',
            address='Bangalore, India',
            email='hr@lmt.in',
            authorized_signatory='Priyanka Pandey',
            signatory_title='Director',
        )
        self.employee = Employee.objects.create(
            name='Aarav Sharma',
            employee_id='LMT001',
            designation='Software Developer Intern',
        )

    def test_offer_letter_form_shows_both_options(self):
        self.client.force_login(self.user)
        resp = self.client.get(reverse('offer_letter_create'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Internship Offer Letter')
        self.assertContains(resp, 'Full-Time Offer Letter')

    def test_internship_offer_letter_includes_all_8_terms(self):
        offer = OfferLetter.objects.create(
            company=self.company,
            employee=self.employee,
            offer_type='INTERNSHIP',
            monthly_basic=10000,
            monthly_pt=0,
            probation_months=6,
            service_agreement_months=12,
        )
        self.client.force_login(self.user)
        resp = self.client.get(reverse('offer_letter_detail', args=[offer.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Software Developer Intern Offer Letter')
        self.assertContains(resp, '1. Stipend &amp; Increment Structure')
        self.assertContains(resp, '₹10,000')
        self.assertContains(resp, '₹13,000')
        self.assertContains(resp, '2. Weekly Off')
        self.assertContains(resp, '3. Leave Policy')
        self.assertContains(resp, '4. Employment Confirmation')
        self.assertContains(resp, '5. One-Year Service Commitment')
        self.assertContains(resp, '6. Notice Period')
        self.assertContains(resp, '7. Hike Recovery Clause')
        self.assertContains(resp, '8. Company Policies, Confidentiality &amp; Termination')

    def test_full_time_offer_letter_keeps_standard_template(self):
        offer = OfferLetter.objects.create(
            company=self.company,
            employee=self.employee,
            offer_type='FULL_TIME',
            monthly_basic=30000,
            monthly_pt=200,
        )
        self.client.force_login(self.user)
        resp = self.client.get(reverse('offer_letter_detail', args=[offer.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Employment Offer')
        self.assertNotContains(resp, 'Software Developer Intern Offer Letter')
        self.assertNotContains(resp, '7. Hike Recovery Clause')

    def test_create_offer_letter_by_entering_new_candidate_name(self):
        self.client.force_login(self.user)
        resp = self.client.post(reverse('offer_letter_create'), {
            'offer_type': 'INTERNSHIP',
            'company': self.company.pk,
            'employee': '',
            'create_candidate_name': 'Riya Verma',
            'create_candidate_designation': 'Software Developer Intern',
            'letter_date': '2026-12-29',
            'start_date': '2027-01-01',
            'monthly_basic': '10000',
            'monthly_pt': '0',
            'probation_months': '6',
            'service_agreement_months': '12',
            'training_reimbursement_months': '2',
        })
        created_offer = OfferLetter.objects.filter(employee__name='Riya Verma').first()
        self.assertIsNotNone(created_offer)
        self.assertRedirects(resp, reverse('offer_letter_detail', args=[created_offer.pk]))
