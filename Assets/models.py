
# # from django.db import models

# # ASSET_TYPES = [
# #     ('Mobile', 'Mobile'),
# #     ('Laptop', 'Laptop'),
# #     ('Fan', 'Fan'),
# #     ('Desktop', 'Desktop'),
# # ]

# # class Asset(models.Model):
# #     serial_no = models.CharField(max_length=100, unique=True)
# #     name = models.CharField(max_length=200)
# #     branch_name = models.CharField(max_length=200)
# #     purchase_date = models.DateField()
# #     asset_type = models.CharField(max_length=50, choices=ASSET_TYPES)
# #     image = models.ImageField(upload_to='assets/', blank=True, null=True)
# #     comment = models.TextField(blank=True, null=True)
# #     active = models.BooleanField(default=True)

# #     def __str__(self):
# #         return f"{self.asset_type} - {self.serial_no}"


# from django.db import models

# ASSET_TYPES = [
#     ('Mobile', 'Mobile'),
#     ('Laptop', 'Laptop'),
#     ('Fan', 'Fan'),
#     ('Desktop', 'Desktop'),
# ]

# class Asset(models.Model):
#     serial_no = models.CharField(max_length=100, unique=True)
#     name = models.CharField(max_length=200)
#     branch_name = models.CharField(max_length=200)
#     purchase_date = models.DateField()
#     asset_type = models.CharField(max_length=50, choices=ASSET_TYPES)
#     image = models.ImageField(upload_to='assets/', blank=True, null=True)
#     comment = models.TextField(blank=True, null=True)
#     active = models.BooleanField(default=True)

#     def __str__(self):
#         return f"{self.asset_type} - {self.serial_no}"

# # Placements section models
# class Company(models.Model):
#     name = models.CharField(max_length=100, unique=True)

#     def __str__(self):
#         return self.name

# class Student(models.Model):
#     name = models.CharField(max_length=200)
#     email = models.EmailField()
#     company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='students')
#     # Add other relevant fields from your Excel file as needed, for example:
#     roll_no = models.CharField(max_length=50, blank=True, null=True)
#     branch = models.CharField(max_length=200, blank=True, null=True)
#     placement_date = models.DateField(blank=True, null=True)

#     def __str__(self):
#         return f"{self.name} ({self.company.name})"
from django.db import models
from django.contrib.auth.models import User

class CustomRole(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=100, default='Intern')
    custom_role = models.ForeignKey(CustomRole, on_delete=models.SET_NULL, null=True, blank=True, related_name='users')
    docgen_employee = models.OneToOneField('documents.Employee', on_delete=models.SET_NULL, null=True, blank=True, related_name='portal_profile')
    employee_id = models.CharField(max_length=50, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} ({self.role})"

ASSET_TYPES = [
    ('Mobile', 'Mobile'),
    ('Laptop', 'Laptop'),
    ('Fan', 'Fan'),
    ('Desktop', 'Desktop'),
]

class Asset(models.Model):
    serial_no = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=200)
    branch_name = models.CharField(max_length=200)
    purchase_date = models.DateField()
    asset_type = models.CharField(max_length=50, choices=ASSET_TYPES)
    image = models.ImageField(upload_to='assets/', blank=True, null=True)
    comment = models.TextField(blank=True, null=True)
    active = models.BooleanField(default=True)
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_assets')

    def __str__(self):
        return f"{self.asset_type} - {self.serial_no}"

class Company(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

class Student(models.Model):
    PIPELINE_STAGE_CHOICES = [
        ('SHORTLISTED', 'Shortlisted'),
        ('R1', 'R1'),
        ('R2', 'R2'),
        ('FINAL', 'Final'),
        ('PLACED', 'Placed'),
    ]
    PIPELINE_ORDER = ['SHORTLISTED', 'R1', 'R2', 'FINAL', 'PLACED']

    id = models.AutoField(primary_key=True)
    shortlisted_candidate_name = models.CharField(max_length=200)
    contact_number = models.CharField(max_length=50, blank=True, null=True)
    email_id = models.EmailField()
    highest_qualification = models.CharField(max_length=200, blank=True, null=True)
    graduating_percentage = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    pass_out_year = models.IntegerField(blank=True, null=True)
    course_undergone_in_learnmore_technologies = models.CharField(max_length=200, blank=True, null=True)
    attended_interview = models.BooleanField(default=False)
    first_round = models.BooleanField(default=False)
    second_round = models.BooleanField(default=False)
    final_round = models.BooleanField(default=False)
    pipeline_stage = models.CharField(max_length=15, choices=PIPELINE_STAGE_CHOICES, default='SHORTLISTED')
    drive_event = models.ForeignKey('CompanyEvent', on_delete=models.SET_NULL, null=True, blank=True, related_name='candidate_drives')
    follow_up_date = models.DateField(blank=True, null=True)
    follow_up_note = models.CharField(max_length=255, blank=True, null=True)
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='students',
        blank=True,
        null=True,       # Allow NULL in database
    )

    def set_pipeline_stage(self, stage):
        """Update pipeline_stage and synchronize legacy round boolean flags."""
        if stage not in self.PIPELINE_ORDER:
            return
        self.pipeline_stage = stage
        if stage == 'SHORTLISTED':
            self.first_round = False
            self.second_round = False
            self.final_round = False
        elif stage == 'R1':
            self.attended_interview = True
            self.first_round = True
            self.second_round = False
            self.final_round = False
        elif stage in ('R2', 'FINAL'):
            self.attended_interview = True
            self.first_round = True
            self.second_round = True
            self.final_round = False
        elif stage == 'PLACED':
            self.attended_interview = True
            self.first_round = True
            self.second_round = True
            self.final_round = True

    @property
    def resolved_stage(self):
        if self.final_round or self.pipeline_stage == 'PLACED':
            return 'PLACED'
        if self.pipeline_stage == 'FINAL':
            return 'FINAL'
        if self.second_round or self.pipeline_stage == 'R2':
            return 'R2'
        if self.first_round or self.pipeline_stage == 'R1':
            return 'R1'
        return 'SHORTLISTED'

    @property
    def stage_index(self):
        return self.PIPELINE_ORDER.index(self.resolved_stage)

    def __str__(self):
        company_name = self.company.name if self.company else "<No Company>"
        return f"{self.shortlisted_candidate_name} ({company_name})"




class Expense(models.Model):
    REIMBURSED_CHOICES = [
        ('YES', 'Yes'),
        ('NO', 'No'),
    ]

    APPROVAL_STATUS_CHOICES = [
        ('PENDING', 'Pending Approval'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    name = models.CharField(max_length=100)
    item = models.CharField(max_length=100)
    date = models.DateField()
    time = models.TimeField()
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_mode = models.CharField(max_length=50)
    reimbursed = models.CharField(
        max_length=3,
        choices=REIMBURSED_CHOICES,
        default='NO',
        verbose_name='Reimbursed (Paid back to employee)'
    )
    approval_status = models.CharField(
        max_length=20,
        choices=APPROVAL_STATUS_CHOICES,
        default='PENDING',
        verbose_name='Approval Status'
    )
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='expenses')

    def __str__(self):
        return f"{self.name} - {self.item} ({self.get_approval_status_display()})"


class PortalLink(models.Model):
    title = models.CharField(max_length=150)
    url = models.URLField()
    description = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.title


class CompanyEvent(models.Model):
    title = models.CharField(max_length=200)
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='events')
    event_date = models.DateField(blank=True, null=True)
    is_placement_drive = models.BooleanField(default=False)
    image = models.ImageField(upload_to='events/', blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.event_date:
            return f"{self.title} ({self.event_date})"
        return self.title


class CallRecording(models.Model):
    CALL_TYPES = [
        ('OUTGOING', 'Outgoing'),
        ('INCOMING', 'Incoming'),
        ('MISSED', 'Missed'),
    ]

    OUTCOME_CHOICES = [
        ('INTERESTED', 'Interested'),
        ('CALLBACK_SCHEDULED', 'Callback Scheduled'),
        ('NOT_REACHABLE', 'Not Reachable'),
    ]

    telecaller = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='call_recordings')
    telecaller_name = models.CharField(max_length=100)
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name='call_recordings')
    candidate_name = models.CharField(max_length=100, blank=True, null=True)
    phone_number = models.CharField(max_length=20)
    call_type = models.CharField(max_length=10, choices=CALL_TYPES, default='OUTGOING')
    outcome = models.CharField(max_length=25, choices=OUTCOME_CHOICES, blank=True, default='')
    next_follow_up_date = models.DateField(blank=True, null=True)
    duration_seconds = models.IntegerField(default=0)
    audio_file = models.FileField(upload_to='call_recordings/%Y/%m/%d/')
    call_timestamp = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.telecaller_name} -> {self.phone_number} ({self.duration_seconds}s)"


class PasswordResetRequest(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('RESOLVED', 'Resolved'),
        ('DISMISSED', 'Dismissed'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='password_reset_requests')
    note = models.CharField(max_length=255, blank=True, null=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='PENDING')
    requested_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(blank=True, null=True)
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_password_resets')

    def __str__(self):
        return f"Reset request for {self.user.username} ({self.status})"


class AttendanceLog(models.Model):
    WORK_MODE_CHOICES = [
        ('OFFICE', 'Office'),
        ('REMOTE', 'Remote / WFH'),
        ('HYBRID', 'Hybrid'),
        ('LEAVE', 'On Leave'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendance_logs')
    work_date = models.DateField()
    check_in = models.TimeField(blank=True, null=True)
    check_out = models.TimeField(blank=True, null=True)
    work_mode = models.CharField(max_length=15, choices=WORK_MODE_CHOICES, default='OFFICE')
    notes = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        unique_together = ('user', 'work_date')
        ordering = ['-work_date', '-id']

    @property
    def worked_hours(self):
        if not self.check_in or not self.check_out:
            return 0.0
        from datetime import datetime
        dt1 = datetime.combine(self.work_date, self.check_in)
        dt2 = datetime.combine(self.work_date, self.check_out)
        if dt2 <= dt1:
            return 0.0
        return round((dt2 - dt1).total_seconds() / 3600, 2)

    def __str__(self):
        return f"{self.user.username} — {self.work_date} ({self.get_work_mode_display()})"


class DailyWorkReport(models.Model):
    TASK_TYPE_CHOICES = [
        ('Feature / Dev', 'Feature / Dev'),
        ('Bug Fix', 'Bug Fix'),
        ('UI / Design', 'UI / Design'),
        ('Testing / QA', 'Testing / QA'),
        ('Support / Ops', 'Support / Ops'),
        ('Meeting / Review', 'Meeting / Review'),
        ('Documentation', 'Documentation'),
    ]
    PRIORITY_CHOICES = [
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
        ('Critical', 'Critical'),
    ]
    STATUS_CHOICES = [
        ('Completed', 'Completed'),
        ('In Progress', 'In Progress'),
        ('Blocked', 'Blocked'),
        ('Pending Review', 'Pending Review'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='daily_work_reports')
    report_date = models.DateField()
    project_module = models.CharField(max_length=150)
    task_title = models.CharField(max_length=200)
    work_done = models.TextField()
    task_type = models.CharField(max_length=60, choices=TASK_TYPE_CHOICES, default='Feature / Dev')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='Medium')
    start_time = models.TimeField()
    end_time = models.TimeField()
    hours_spent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='Completed')
    blocker = models.CharField(max_length=255, blank=True, default='None')
    next_step = models.CharField(max_length=255, blank=True, default='')
    reference_link = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-report_date', '-start_time', '-id']

    @property
    def day_name(self):
        return self.report_date.strftime('%A')

    def save(self, *args, **kwargs):
        from datetime import datetime
        from decimal import Decimal
        if self.start_time and self.end_time and (not self.hours_spent or Decimal(str(self.hours_spent)) <= 0):
            dt1 = datetime.combine(self.report_date, self.start_time)
            dt2 = datetime.combine(self.report_date, self.end_time)
            if dt2 > dt1:
                self.hours_spent = Decimal(str(round((dt2 - dt1).total_seconds() / 3600, 2)))
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} | {self.report_date} | {self.task_title}"

