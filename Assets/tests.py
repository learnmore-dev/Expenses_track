from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Asset, Expense, UserProfile


class PortalLoginTests(TestCase):
    def setUp(self):
        self.employee = User.objects.create_user(username='emp1', password='Password123!')
        UserProfile.objects.create(user=self.employee, role='Intern')

        self.other_employee = User.objects.create_user(username='emp2', password='Password123!')
        UserProfile.objects.create(user=self.other_employee, role='Intern')

        self.admin_user = User.objects.create_user(username='admin1', password='Password123!')
        UserProfile.objects.create(user=self.admin_user, role='Admin')

    def test_login_page_renders_admin_and_employee_options(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Employee Login')
        self.assertContains(response, 'Admin Login')

    def test_employee_login_redirects_to_home(self):
        response = self.client.post(reverse('login'), {
            'username': 'emp1',
            'password': 'Password123!',
            'login_type': 'employee',
        })
        self.assertRedirects(response, reverse('home'))

    def test_employee_cannot_sign_in_via_admin_login(self):
        response = self.client.post(reverse('login'), {
            'username': 'emp1',
            'password': 'Password123!',
            'login_type': 'admin',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'does not have Admin privileges')
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_admin_login_redirects_to_admin_dashboard(self):
        response = self.client.post(reverse('login'), {
            'username': 'admin1',
            'password': 'Password123!',
            'login_type': 'admin',
        })
        self.assertRedirects(response, reverse('admin_dashboard'))

    def test_employee_portal_sidebar_shows_only_home_assets_and_expense_logs(self):
        self.client.force_login(self.employee)
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<span>Home</span>')
        self.assertContains(response, '<span>Assets</span>')
        self.assertContains(response, '<span>Expense Logs</span>')
        self.assertNotContains(response, '<span>Placements</span>')
        self.assertNotContains(response, '<span>Document Studio</span>')
        self.assertNotContains(response, '<span>Daily Reports</span>')

    def test_employee_sees_only_their_own_assets_and_expenses(self):
        Asset.objects.create(
            serial_no='SN-EMP1',
            name='Emp1 Laptop',
            branch_name='BLR',
            purchase_date='2026-01-01',
            asset_type='Laptop',
            assigned_to=self.employee,
        )
        Asset.objects.create(
            serial_no='SN-EMP2',
            name='Emp2 Laptop',
            branch_name='BLR',
            purchase_date='2026-01-01',
            asset_type='Laptop',
            assigned_to=self.other_employee,
        )

        Expense.objects.create(
            name='emp1',
            item='Emp1 Mouse',
            date='2026-01-02',
            time='10:00:00',
            amount=500,
            payment_mode='UPI',
            created_by=self.employee,
        )
        Expense.objects.create(
            name='emp2',
            item='Emp2 Keyboard',
            date='2026-01-02',
            time='11:00:00',
            amount=1200,
            payment_mode='Cash',
            created_by=self.other_employee,
        )

        self.client.force_login(self.employee)

        assets_resp = self.client.get(reverse('registered_assets'))
        self.assertEqual(assets_resp.status_code, 200)
        self.assertContains(assets_resp, 'Emp1 Laptop')
        self.assertNotContains(assets_resp, 'Emp2 Laptop')

        expenses_resp = self.client.get(reverse('expense_registered'))
        self.assertEqual(expenses_resp.status_code, 200)
        self.assertContains(expenses_resp, 'Emp1 Mouse')
        self.assertNotContains(expenses_resp, 'Emp2 Keyboard')
