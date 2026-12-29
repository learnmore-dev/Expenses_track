from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login as auth_login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.utils.http import url_has_allowed_host_and_scheme
from django.http import HttpResponse
from django.conf import settings
from django.contrib import messages
from django.utils import timezone
from functools import wraps
from django.contrib.auth.models import User
from .forms import AssetForm, ExcelUploadForm, ExpenseForm, FacultyLoginForm, StudentForm, DailyWorkReportForm
from .models import Asset, Company, Student, Expense, PortalLink, CompanyEvent, UserProfile, CustomRole, CallRecording, PasswordResetRequest, AttendanceLog, DailyWorkReport
from documents.models import Employee as DocEmployee, OfferLetter as DocOfferLetter, Payslip as DocPayslip
import pandas as pd
import os
import datetime
from django.http import JsonResponse
from django.db.models import Sum, Q
from django.views.decorators.csrf import csrf_exempt



EXCEL_FILE_PATH = r"C:\Users\abhis\Downloads\Learnmore placemnet Student Data.xlsx"

def _is_portal_admin(request):
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated:
        return False
    user_role = user.profile.role.strip().lower() if (hasattr(user, 'profile') and user.profile.role) else ''
    return user.is_superuser or bool(request.session.get('is_faculty')) or (user_role == 'admin')


# Decorator to ensure faculty/admin access
def faculty_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not _is_portal_admin(request):
            messages.error(request, "You need faculty access to view this page.")
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


@login_required
def index(request):
    if request.user.is_authenticated:
        return redirect('home')
    else:
        return redirect('login')


def portal_login(request):
    """Handle login with explicit Employee and Admin login modes."""
    if request.user.is_authenticated:
        return redirect('home')

    raw_type = (request.POST.get('login_type') if request.method == 'POST' else request.GET.get('type')) or 'employee'
    login_type = 'admin' if raw_type.strip().lower() == 'admin' else 'employee'
    next_url = request.POST.get('next') or request.GET.get('next') or ''

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            user_role = user.profile.role.strip().lower() if (hasattr(user, 'profile') and user.profile.role) else ''
            is_admin = user.is_superuser or (user_role == 'admin')

            if login_type == 'admin' and not is_admin:
                form.add_error(None, "This account does not have Admin privileges. Please switch to Employee Login.")
            else:
                auth_login(request, user)
                if next_url and url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    return redirect(next_url)
                return redirect('admin_dashboard' if (login_type == 'admin' and is_admin) else 'home')
    else:
        form = AuthenticationForm(request)

    return render(request, 'Assets/login.html', {
        'form': form,
        'next': next_url,
        'login_type': login_type,
    })


def register(request):
    messages.info(request, "Public self-registration is disabled. Employee accounts are created directly by the Admin.")
    return redirect('login')


@login_required
def home(request):
    events = CompanyEvent.objects.all().order_by('-created_at')
    portals = PortalLink.objects.all().order_by('id')
    return render(request, 'Assets/home.html', {
        'events': events,
        'portals': portals,
    })


@login_required
def global_search(request):
    query = (request.GET.get('q') or request.GET.get('search') or '').strip()
    scope = (request.GET.get('scope') or 'all').strip().lower()
    valid_scopes = {'all', 'candidates', 'assets', 'employees', 'offers', 'calls'}
    if scope not in valid_scopes:
        scope = 'all'

    user_role = request.user.profile.role.lower() if (hasattr(request.user, 'profile') and request.user.profile.role) else ''
    is_admin = request.user.is_superuser or bool(request.session.get('is_faculty')) or (user_role == 'admin')
    is_faculty = bool(request.session.get('is_faculty'))

    candidates = []
    assets = []
    portal_users = []
    docgen_employees = []
    offer_letters = []
    call_recordings = []

    if query:
        candidates = list(
            Student.objects.select_related('company')
            .filter(
                Q(shortlisted_candidate_name__icontains=query) |
                Q(email_id__icontains=query) |
                Q(contact_number__icontains=query) |
                Q(course_undergone_in_learnmore_technologies__icontains=query) |
                Q(company__name__icontains=query)
            )
            .order_by('-id')[:25]
        )

        asset_qs = Asset.objects.select_related('assigned_to').filter(
            Q(serial_no__icontains=query) |
            Q(name__icontains=query) |
            Q(asset_type__icontains=query) |
            Q(branch_name__icontains=query) |
            Q(comment__icontains=query) |
            Q(assigned_to__username__icontains=query)
        )
        if not is_admin:
            asset_qs = asset_qs.filter(assigned_to=request.user)
        assets = list(asset_qs.order_by('-id')[:25])

        if is_admin:
            portal_users = list(
                User.objects.select_related('profile', 'profile__docgen_employee')
                .filter(
                    Q(username__icontains=query) |
                    Q(email__icontains=query) |
                    Q(first_name__icontains=query) |
                    Q(last_name__icontains=query) |
                    Q(profile__employee_id__icontains=query) |
                    Q(profile__department__icontains=query) |
                    Q(profile__role__icontains=query)
                )
                .distinct()
                .order_by('-id')[:25]
            )

        docgen_employees = list(
            DocEmployee.objects.filter(
                Q(name__icontains=query) |
                Q(employee_id__icontains=query) |
                Q(designation__icontains=query) |
                Q(email__icontains=query)
            )
            .order_by('-id')[:25]
        )

        offer_letters = list(
            DocOfferLetter.objects.select_related('company', 'employee')
            .filter(
                Q(employee__name__icontains=query) |
                Q(employee__employee_id__icontains=query) |
                Q(employee__designation__icontains=query) |
                Q(company__name__icontains=query) |
                Q(company__short_name__icontains=query)
            )
            .order_by('-letter_date', '-id')[:25]
        )

        call_qs = CallRecording.objects.select_related('telecaller').filter(
            Q(phone_number__icontains=query) |
            Q(candidate_name__icontains=query) |
            Q(telecaller_name__icontains=query) |
            Q(notes__icontains=query)
        )
        if not is_admin:
            call_qs = call_qs.filter(telecaller=request.user)
        call_recordings = list(call_qs.order_by('-id')[:25])

    employees_total = len(portal_users) + len(docgen_employees)
    total_results = (
        len(candidates) + len(assets) + employees_total + len(offer_letters) + len(call_recordings)
    )

    return render(request, 'Assets/global_search.html', {
        'query': query,
        'scope': scope,
        'is_admin': is_admin,
        'is_faculty': is_faculty,
        'candidates': candidates,
        'assets': assets,
        'portal_users': portal_users,
        'docgen_employees': docgen_employees,
        'employees_total': employees_total,
        'offer_letters': offer_letters,
        'call_recordings': call_recordings,
        'total_results': total_results,
    })


@login_required
def faculty_login(request):
    if request.method == 'POST':
        form = FacultyLoginForm(request.POST)
        if form.is_valid():
            pin = form.cleaned_data['pin_code']
            if pin == getattr(settings, "FACULTY_PIN", "1234"):
                request.session['is_faculty'] = True
                messages.success(request, "Admin access granted! Full Add & Edit permissions unlocked.")
                return redirect('home')
            else:
                messages.error(request, "Invalid code. Access denied.")
    else:
        form = FacultyLoginForm()
    return render(request, 'Assets/faculty_login.html', {'form': form})


@login_required
@faculty_required
def add_asset(request, asset_type):
    if request.method == 'POST':
        form = AssetForm(request.POST, request.FILES)
        if form.is_valid():
            asset = form.save(commit=False)
            asset.asset_type = asset_type
            asset.save()
            form.save_m2m()
            return redirect('registered_assets')
    else:
        form = AssetForm()
    return render(request, 'Assets/add_asset.html', {'form': form, 'asset_type': asset_type})


@login_required
def registered_assets(request):
    is_admin = _is_portal_admin(request)
    if is_admin:
        assets = Asset.objects.all().order_by('-id')
    else:
        assets = Asset.objects.filter(assigned_to=request.user).order_by('-id')
    return render(request, 'Assets/registered_assets.html', {'assets': assets, 'is_admin': is_admin})


@login_required
@faculty_required
def edit_asset(request, pk):
    asset = get_object_or_404(Asset, pk=pk)
    if request.method == 'POST':
        form = AssetForm(request.POST, request.FILES, instance=asset)
        if form.is_valid():
            form.save()
            return redirect('registered_assets')
    else:
        form = AssetForm(instance=asset)
    return render(request, 'Assets/add_asset.html', {'form': form, 'asset_type': asset.asset_type})


@login_required
@faculty_required
def delete_asset(request, pk):
    asset = get_object_or_404(Asset, pk=pk)
    if request.method == 'POST':
        asset.delete()
        return redirect('registered_assets')
    return render(request, 'Assets/delete_confirm.html', {'asset': asset})


def _normalize_phone(phone):
    digits = ''.join(ch for ch in str(phone or '') if ch.isdigit())
    if len(digits) < 6:
        return ''
    return digits[-10:] if len(digits) > 10 else digits


def _parse_optional_date(raw_value):
    val = (raw_value or '').strip()
    if not val:
        return None
    try:
        return datetime.date.fromisoformat(val)
    except ValueError:
        return None


def _match_student_by_phone(phone_number):
    norm = _normalize_phone(phone_number)
    if not norm:
        return None
    candidates = Student.objects.exclude(contact_number__isnull=True).exclude(contact_number='').only(
        'id', 'contact_number', 'shortlisted_candidate_name'
    ).order_by('-id')
    for stu in candidates:
        if _normalize_phone(stu.contact_number) == norm:
            return stu
    return None


def _candidate_call_recordings(student_records):
    records = list(student_records)
    if not records:
        return []
    record_ids = [r.id for r in records]
    phone_keys = {_normalize_phone(r.contact_number) for r in records if _normalize_phone(r.contact_number)}

    all_calls = CallRecording.objects.select_related('student', 'telecaller').order_by('-call_timestamp', '-id')
    matched = []
    for call in all_calls:
        if call.student_id in record_ids:
            matched.append(call)
            continue
        call_phone = _normalize_phone(call.phone_number)
        if call_phone and call_phone in phone_keys:
            matched.append(call)
    return matched


@login_required
def placements(request):
    db_companies = list(Company.objects.values_list('name', flat=True))
    
    excel_companies = []
    excel_students = []
    if os.path.exists(EXCEL_FILE_PATH):
        try:
            df = pd.read_excel(EXCEL_FILE_PATH)
            df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
            df.rename(columns={'highest_qualificati_on': 'highest_qualification'}, inplace=True)
            df['company'] = df['company'].astype(str).str.strip().str.upper()
            df = df.fillna('')
            if 'id' not in df.columns:
                df['id'] = df.index + 1
            excel_companies = list(df['company'].unique())
            excel_students = df.to_dict(orient='records')
        except Exception:
            pass

    all_company_names = sorted(list(set(db_companies + excel_companies)))
    companies = ['ALL'] + [c for c in all_company_names if c]

    search_query = request.GET.get('search', '').strip()
    selected_company = request.GET.get('company')
    selected_stage = request.GET.get('stage', 'ALL').strip().upper()
    if selected_stage not in ('ALL', 'SHORTLISTED', 'R1', 'R2', 'FINAL', 'PLACED', 'FOLLOWUP'):
        selected_stage = 'ALL'

    today = timezone.localdate()
    upcoming_drives = list(
        CompanyEvent.objects.select_related('company')
        .filter(event_date__gte=today)
        .order_by('event_date', '-created_at')
    )
    upcoming_by_company = {}
    for ev in upcoming_drives:
        if ev.company_id and ev.company_id not in upcoming_by_company:
            upcoming_by_company[ev.company_id] = ev

    # Index call recordings by student_id and normalized phone to avoid N+1 queries
    calls_by_student_id = {}
    calls_by_phone = {}
    for call in CallRecording.objects.select_related('student').order_by('-call_timestamp', '-id'):
        if call.student_id:
            calls_by_student_id.setdefault(call.student_id, []).append(call)
        norm = _normalize_phone(call.phone_number)
        if norm:
            calls_by_phone.setdefault(norm, []).append(call)

    # Group DB Students by email_id & name
    all_db_students = Student.objects.all().select_related('company', 'drive_event', 'drive_event__company')

    # Extract unique candidates
    grouped_candidates = {}
    for st in all_db_students:
        key = (st.email_id.lower().strip(), st.shortlisted_candidate_name.lower().strip())
        if key not in grouped_candidates:
            grouped_candidates[key] = {
                'primary_id': st.id,
                'name': st.shortlisted_candidate_name,
                'email': st.email_id,
                'contact': st.contact_number,
                'records': [],
            }
        grouped_candidates[key]['records'].append(st)

    stage_labels = dict(Student.PIPELINE_STAGE_CHOICES)
    pipeline_counts = {
        'ALL': 0,
        'SHORTLISTED': 0,
        'R1': 0,
        'R2': 0,
        'FINAL': 0,
        'PLACED': 0,
        'FOLLOWUP': 0,
    }
    due_followups = []

    # Process grouped summaries
    students_summary = []
    for key, cand in grouped_candidates.items():
        records = cand['records']
        company_names = [r.company.name for r in records if r.company]
        
        # Filter by selected company if specified
        if selected_company and selected_company != 'ALL':
            if not any(c.upper() == selected_company.upper() for c in company_names):
                continue

        # Filter by search query
        if search_query:
            if search_query.lower() not in cand['name'].lower() and search_query.lower() not in cand['email'].lower():
                continue

        total_interviews = sum(1 for r in records if r.attended_interview)
        placed_records = [r for r in records if r.final_round or r.resolved_stage == 'PLACED']
        placed_companies = [r.company.name for r in placed_records if r.company]
        primary_course = next((r.course_undergone_in_learnmore_technologies for r in records if r.course_undergone_in_learnmore_technologies), '')
        primary_company = placed_companies[0] if placed_companies else (company_names[0] if company_names else '')

        best_record = max(records, key=lambda r: r.stage_index)
        highest_stage = best_record.resolved_stage
        highest_stage_idx = best_record.stage_index

        # Match calls for candidate
        seen_call_ids = set()
        cand_calls = []
        for r in records:
            for c in calls_by_student_id.get(r.id, []):
                if c.id not in seen_call_ids:
                    seen_call_ids.add(c.id)
                    cand_calls.append(c)
            norm_r = _normalize_phone(r.contact_number)
            for c in calls_by_phone.get(norm_r, []):
                if c.id not in seen_call_ids:
                    seen_call_ids.add(c.id)
                    cand_calls.append(c)
        cand_calls.sort(key=lambda c: (c.call_timestamp, c.id), reverse=True)
        latest_call = cand_calls[0] if cand_calls else None

        # Determine upcoming drive & follow-up reminder
        linked_drives = [r.drive_event for r in records if r.drive_event]
        for r in records:
            if r.company_id and r.company_id in upcoming_by_company:
                ev = upcoming_by_company[r.company_id]
                if ev not in linked_drives:
                    linked_drives.append(ev)
        dated_drives = [d for d in linked_drives if d.event_date]
        next_drive = min(dated_drives, key=lambda d: d.event_date) if dated_drives else (linked_drives[0] if linked_drives else None)

        followup_candidates = []
        for r in records:
            if r.follow_up_date:
                followup_candidates.append((r.follow_up_date, r.follow_up_note or 'Placement follow-up'))
        for c in cand_calls:
            if c.next_follow_up_date:
                label = c.get_outcome_display() or 'Call follow-up'
                followup_candidates.append((c.next_follow_up_date, f"{label}: {c.notes[:40]}" if c.notes else label))
        followup_candidates.sort(key=lambda item: item[0])
        next_follow_up = followup_candidates[0][0] if followup_candidates else None
        follow_up_note = followup_candidates[0][1] if followup_candidates else ''

        if placed_companies:
            final_status = f"Placed at {', '.join(placed_companies)}"
        elif highest_stage == 'FINAL':
            final_status = "Final Round"
        elif any(r.first_round or r.second_round or r.attended_interview for r in records) or highest_stage in ('R1', 'R2'):
            final_status = "Interviewing"
        else:
            final_status = "Registered"

        pipeline_counts['ALL'] += 1
        pipeline_counts[highest_stage] += 1
        if next_follow_up:
            pipeline_counts['FOLLOWUP'] += 1
            if next_follow_up <= today + datetime.timedelta(days=7):
                due_followups.append({
                    'student_id': cand['primary_id'],
                    'name': cand['name'],
                    'company': primary_company,
                    'date': next_follow_up,
                    'note': follow_up_note,
                    'is_overdue': next_follow_up < today,
                    'is_today': next_follow_up == today,
                })

        if selected_stage == 'FOLLOWUP' and not next_follow_up:
            continue
        elif selected_stage not in ('ALL', 'FOLLOWUP') and highest_stage != selected_stage:
            continue

        students_summary.append({
            'id': cand['primary_id'],
            'name': cand['name'],
            'email': cand['email'],
            'contact': cand['contact'],
            'course': primary_course,
            'primary_company': primary_company,
            'all_companies': company_names,
            'placed_companies': placed_companies,
            'total_interviews': total_interviews,
            'total_companies_placed': len(placed_companies),
            'final_status': final_status,
            'stage': highest_stage,
            'stage_label': stage_labels.get(highest_stage, highest_stage),
            'stage_index': highest_stage_idx,
            'next_drive': next_drive,
            'next_follow_up': next_follow_up,
            'follow_up_note': follow_up_note,
            'latest_call': latest_call,
            'calls_count': len(cand_calls),
            'is_db': True,
        })

    # Add Excel records if any
    if excel_students:
        for rec in excel_students:
            s_name = str(rec.get('shortlisted_candidate_name', '')).strip()
            if not s_name:
                continue
            if search_query and search_query.lower() not in s_name.lower():
                continue
            c_name = str(rec.get('company', '')).strip().upper()
            if selected_company and selected_company != 'ALL' and selected_company.upper() != c_name:
                continue
            is_placed = bool(rec.get('final_round', False))
            ex_stage = 'PLACED' if is_placed else ('R2' if rec.get('second_round') else ('R1' if rec.get('first_round') else 'SHORTLISTED'))
            pipeline_counts['ALL'] += 1
            pipeline_counts[ex_stage] += 1
            if selected_stage == 'FOLLOWUP':
                continue
            if selected_stage != 'ALL' and ex_stage != selected_stage:
                continue
            status = f"Placed at {c_name}" if is_placed else "Registered"
            students_summary.append({
                'id': rec.get('id', 0),
                'name': s_name,
                'email': str(rec.get('email_id', '')),
                'contact': str(rec.get('contact_number', '')),
                'course': str(rec.get('course_undergone_in_learnmore_technologies', '')),
                'primary_company': c_name,
                'all_companies': [c_name] if c_name else [],
                'placed_companies': [c_name] if is_placed and c_name else [],
                'total_interviews': 1 if rec.get('attended_interview') else 0,
                'total_companies_placed': 1 if is_placed else 0,
                'final_status': status,
                'stage': ex_stage,
                'stage_label': stage_labels.get(ex_stage, ex_stage),
                'stage_index': Student.PIPELINE_ORDER.index(ex_stage),
                'next_drive': None,
                'next_follow_up': None,
                'follow_up_note': '',
                'latest_call': None,
                'calls_count': 0,
                'is_db': False,
            })

    due_followups.sort(key=lambda item: item['date'])

    context = {
        'companies': companies,
        'students': students_summary,
        'selected_company': selected_company,
        'selected_stage': selected_stage,
        'search_query': search_query,
        'pipeline_stages': Student.PIPELINE_STAGE_CHOICES,
        'pipeline_counts': pipeline_counts,
        'upcoming_drives': upcoming_drives[:6],
        'due_followups': due_followups[:8],
        'can_manage_events': _is_portal_admin(request),
        'today': today,
    }
    return render(request, 'Assets/all_placements.html', context)


@login_required
@faculty_required
def add_student(request):
    if request.method == 'POST':
        form = StudentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Candidate interview record successfully saved to Placement Directory!")
            return redirect('placements')
    else:
        form = StudentForm()

    existing_candidates = list(Student.objects.values('shortlisted_candidate_name', 'email_id', 'contact_number', 'highest_qualification', 'course_undergone_in_learnmore_technologies', 'pass_out_year', 'graduating_percentage').distinct())
    
    return render(request, 'Assets/add_student.html', {
        'form': form,
        'existing_candidates': existing_candidates,
    })


@login_required
@faculty_required
def edit_student(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, f"Candidate '{student.shortlisted_candidate_name}' updated successfully!")
            return redirect('placements')
    else:
        form = StudentForm(instance=student)
    return render(request, 'Assets/add_student.html', {'form': form, 'is_edit': True, 'student': student})


@login_required
@faculty_required
def delete_student(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        name = student.shortlisted_candidate_name or f"Candidate #{student.id}"
        student.delete()
        messages.success(request, f"Candidate '{name}' removed from Placement Directory.")
        return redirect('placements')
    return render(request, 'Assets/delete_student_confirm.html', {'student': student})


@login_required
@faculty_required
def manage_companies(request):
    if request.method == 'POST':
        company_name = request.POST.get('name', '').strip().upper()
        if company_name:
            company, created = Company.objects.get_or_create(name=company_name)
            if created:
                messages.success(request, f"Company '{company_name}' successfully added to directory!")
            else:
                messages.error(request, f"Company '{company_name}' already exists.")
            return redirect('manage_companies')

    companies = Company.objects.all().order_by('name')
    return render(request, 'Assets/manage_companies.html', {'companies': companies})


@login_required
@faculty_required
def delete_company(request, pk):
    company = get_object_or_404(Company, pk=pk)
    if request.method == 'POST':
        c_name = company.name
        company.delete()
        messages.success(request, f"Company '{c_name}' removed from directory.")
        return redirect('manage_companies')
    return redirect('manage_companies')


@login_required
@faculty_required
def manage_portals(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        url = request.POST.get('url', '').strip()
        description = request.POST.get('description', '').strip()

        if title and url:
            PortalLink.objects.create(title=title, url=url, description=description)
            messages.success(request, f"Portal link '{title}' added successfully!")
            return redirect('manage_portals')

    portals = PortalLink.objects.all().order_by('id')
    return render(request, 'Assets/manage_portals.html', {'portals': portals})


@login_required
@faculty_required
def delete_portal(request, pk):
    portal = get_object_or_404(PortalLink, pk=pk)
    if request.method == 'POST':
        t_name = portal.title
        portal.delete()
        messages.success(request, f"Portal '{t_name}' removed.")
        return redirect('manage_portals')
    return redirect('manage_portals')


@login_required
def manage_events(request):
    if not _is_portal_admin(request):
        if request.method == 'POST':
            messages.error(request, "Admin or faculty access is required to manage company events.")
        return redirect('student_events')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        image = request.FILES.get('image')
        company_id = request.POST.get('company')
        event_date = _parse_optional_date(request.POST.get('event_date'))
        is_placement_drive = bool(request.POST.get('is_placement_drive'))

        company_obj = Company.objects.filter(pk=company_id).first() if company_id else None

        if title:
            CompanyEvent.objects.create(
                title=title,
                company=company_obj,
                event_date=event_date,
                is_placement_drive=is_placement_drive,
                description=description,
                image=image
            )
            messages.success(request, f"Company Event '{title}' successfully published!")
            return redirect('manage_events')

    events = CompanyEvent.objects.select_related('company').all().order_by('-event_date', '-created_at')
    companies = Company.objects.all().order_by('name')
    return render(request, 'Assets/manage_events.html', {'events': events, 'companies': companies})


@login_required
def delete_event(request, pk):
    if not _is_portal_admin(request):
        messages.error(request, "Admin or faculty access is required to delete company events.")
        return redirect('student_events')

    event = get_object_or_404(CompanyEvent, pk=pk)
    if request.method == 'POST':
        e_title = event.title
        event.delete()
        messages.success(request, f"Event '{e_title}' removed.")
        return redirect('manage_events')
    return redirect('manage_events')


@login_required
def student_events(request):
    events = CompanyEvent.objects.select_related('company').all().order_by('-event_date', '-created_at')
    return render(request, 'Assets/student_events.html', {'events': events})


@login_required
def placement_detail(request, student_id):
    # Check DB first
    db_student = Student.objects.filter(id=student_id).first()
    if db_student:
        all_records = list(
            Student.objects.filter(email_id__iexact=db_student.email_id)
            .select_related('company', 'drive_event', 'drive_event__company')
        )
        placed_companies = [r.company.name for r in all_records if r.final_round and r.company]
        all_companies = [r.company.name for r in all_records if r.company]
        company_ids = [r.company_id for r in all_records if r.company_id]
        primary_course = next((r.course_undergone_in_learnmore_technologies for r in all_records if r.course_undergone_in_learnmore_technologies), '')
        primary_company = placed_companies[0] if placed_companies else (all_companies[0] if all_companies else '')
        total_interviews = sum(1 for r in all_records if r.attended_interview)
        best_record = max(all_records, key=lambda r: r.stage_index)
        today = timezone.localdate()

        candidate_calls = _candidate_call_recordings(all_records)
        company_events = list(CompanyEvent.objects.select_related('company').order_by('-event_date', '-created_at'))
        upcoming_drives = []
        seen_drive_ids = set()
        for r in all_records:
            if r.drive_event and r.drive_event_id not in seen_drive_ids:
                seen_drive_ids.add(r.drive_event_id)
                upcoming_drives.append(r.drive_event)
        for ev in company_events:
            if ev.company_id in company_ids and ev.event_date and ev.event_date >= today and ev.id not in seen_drive_ids:
                seen_drive_ids.add(ev.id)
                upcoming_drives.append(ev)

        can_edit_pipeline = _is_portal_admin(request)
        stage_labels = dict(Student.PIPELINE_STAGE_CHOICES)

        context = {
            'student_records': all_records,
            'student_name': db_student.shortlisted_candidate_name,
            'email_id': db_student.email_id,
            'contact_number': db_student.contact_number,
            'student_id': db_student.id,
            'primary_course': primary_course,
            'primary_company': primary_company,
            'total_interviews': total_interviews,
            'placed_companies': placed_companies,
            'pipeline_stages': Student.PIPELINE_STAGE_CHOICES,
            'highest_stage': best_record.resolved_stage,
            'highest_stage_label': stage_labels.get(best_record.resolved_stage, best_record.resolved_stage),
            'highest_stage_index': best_record.stage_index,
            'candidate_calls': candidate_calls,
            'outcome_choices': CallRecording.OUTCOME_CHOICES,
            'company_events': company_events,
            'upcoming_drives': upcoming_drives,
            'can_edit_pipeline': can_edit_pipeline,
            'today': today,
            'is_db': True,
        }
        return render(request, 'Assets/placement_detail.html', context)

    # Fallback to Excel if present
    if os.path.exists(EXCEL_FILE_PATH):
        try:
            df = pd.read_excel(EXCEL_FILE_PATH)
            df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
            df.rename(columns={'highest_qualificati_on': 'highest_qualification'}, inplace=True)
            df['company'] = df['company'].astype(str).str.strip().str.upper()
            df = df.fillna('')
            if 'id' not in df.columns:
                df['id'] = df.index + 1

            student_record = df[df['id'] == int(student_id)]
            if not student_record.empty:
                student = student_record.iloc[0]
                email = student['email_id']
                contact = student['contact_number']
                all_records = df[(df['email_id'] == email) & (df['contact_number'] == contact)]
                context = {
                    'student_records': all_records.to_dict(orient='records'),
                    'student_name': student['shortlisted_candidate_name'],
                    'email_id': email,
                    'contact_number': contact,
                    'is_db': False,
                }
                return render(request, 'Assets/placement_detail.html', context)
        except Exception:
            pass

    return HttpResponse("Candidate record not found", status=404)


@login_required
@faculty_required
def upload_students(request):
    if request.method == 'POST':
        form = ExcelUploadForm(request.POST, request.FILES)
        if form.is_valid():
            df = pd.read_excel(request.FILES['file'])
            df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
            for _, row in df.iterrows():
                company_name = row.get('company', '').strip()
                company, _ = Company.objects.get_or_create(name=company_name)
                Student.objects.create(
                    shortlisted_candidate_name=row.get('shortlisted_candidate_name', ''),
                    contact_number=row.get('contact_number', ''),
                    email_id=row.get('email_id', ''),
                    highest_qualification=row.get('highest_qualification', ''),
                    graduating_percentage=row.get('graduating_percentage', None),
                    pass_out_year=row.get('pass_out_year', None),
                    course_undergone_in_learnmore_technologies=row.get('course_undergone_in_learnmore_technologies', ''),
                    attended_interview=row.get('attended_interview', False),
                    first_round=row.get('first_round', False),
                    second_round=row.get('second_round', False),
                    final_round=row.get('final_round', False),
                    company=company,
                )
            return redirect('placements')
    else:
        form = ExcelUploadForm()
    return render(request, 'Assets/upload.html', {'form': form})


@login_required
def download_students(request):
    company_name = (request.GET.get('company') or 'ALL').strip()
    search_q = (request.GET.get('search') or '').strip()

    if company_name.upper() == 'ALL':
        students = Student.objects.select_related('company').all().order_by('-id')
        safe_name = 'all_companies'
    else:
        students = Student.objects.select_related('company').filter(company__name__iexact=company_name).order_by('-id')
        safe_name = ''.join(ch if (ch.isalnum() or ch in ('-', '_')) else '_' for ch in company_name).strip('_') or 'company'

    if search_q:
        students = students.filter(
            Q(shortlisted_candidate_name__icontains=search_q) |
            Q(email_id__icontains=search_q) |
            Q(contact_number__icontains=search_q) |
            Q(course_undergone_in_learnmore_technologies__icontains=search_q)
        )

    if students.exists():
        df = pd.DataFrame(list(students.values(
            'shortlisted_candidate_name', 'contact_number', 'email_id',
            'highest_qualification', 'graduating_percentage', 'pass_out_year',
            'course_undergone_in_learnmore_technologies', 'attended_interview',
            'first_round', 'second_round', 'final_round', 'company__name'
        )))
        df.rename(columns={'company__name': 'company'}, inplace=True)

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{safe_name}_students.xlsx"'
        df.to_excel(response, index=False)
        return response

    messages.info(request, "No candidate records found to export.")
    return redirect('placements')


@login_required
def it_courses(request):
    return render(request, 'it_courses.html')


@login_required
def business(request):
    return render(request, 'business.html')


@login_required
def management(request):
    return render(request, 'management.html')


@login_required
def personal(request):
    return render(request, 'personal.html')


@login_required
def teaching(request):
    return render(request, 'teaching.html')


@login_required
def expense_tracker(request):
    user_role = request.user.profile.role.lower() if (hasattr(request.user, 'profile') and request.user.profile.role) else ''
    is_admin = request.user.is_superuser or (user_role == 'admin')
    success = False
    if request.method == 'POST':
        form = ExpenseForm(request.POST, initial_user=request.user, is_admin=is_admin)
        if form.is_valid():
            exp = form.save(commit=False)
            exp.name = form.cleaned_data['name']
            target_u = User.objects.filter(username__iexact=exp.name).first()
            exp.created_by = target_u or request.user
            if is_admin:
                exp.approval_status = 'APPROVED'
            else:
                exp.approval_status = 'PENDING'
            exp.save()
            success = True
            form = ExpenseForm(initial={'name': request.user.username}, initial_user=request.user, is_admin=is_admin)
    else:
        form = ExpenseForm(initial={'name': request.user.username}, initial_user=request.user, is_admin=is_admin)

    return render(request, 'Assets/expense_tracker.html', {
        'form': form,
        'success': success,
    })


@login_required
@faculty_required
def approve_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == 'POST':
        expense.approval_status = 'APPROVED'
        expense.save()
        messages.success(request, f"Expense '{expense.item}' for ₹{expense.amount} has been APPROVED.")
    return redirect('expense_registered')


@login_required
@faculty_required
def reject_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == 'POST':
        expense.approval_status = 'REJECTED'
        expense.save()
        messages.warning(request, f"Expense '{expense.item}' for ₹{expense.amount} has been REJECTED.")
    return redirect('expense_registered')


@login_required
def expense_registered(request):
    is_admin = _is_portal_admin(request)
    if is_admin:
        expenses = Expense.objects.all().order_by('-date', '-time')
    else:
        expenses = Expense.objects.filter(
            Q(created_by=request.user) | Q(created_by__isnull=True, name__iexact=request.user.username)
        ).order_by('-date', '-time')
    return render(request, 'Assets/expense_registered.html', {'expenses': expenses, 'is_admin': is_admin})


@login_required
@faculty_required
def expense_update(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            form.save()
            return redirect('expense_registered')
    else:
        form = ExpenseForm(instance=expense)
    return render(request, 'Assets/expense_update.html', {'form': form, 'expense': expense})


def is_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'



@login_required
def faculty_login(request):
    if request.method == 'POST':
        form = FacultyLoginForm(request.POST)
        if form.is_valid():
            pin = form.cleaned_data['pin_code']
            if pin == getattr(settings, "FACULTY_PIN", "1234"):
                request.session['is_faculty'] = True
                if is_ajax(request):
                    return JsonResponse({'success': True})
                messages.success(request, "Faculty access granted")
                return redirect('home')
            else:
                if is_ajax(request):
                    return JsonResponse({'success': False, 'error': 'Invalid PIN'}, status=400)
                messages.error(request, "Invalid PIN")
    else:
        form = FacultyLoginForm()
    if is_ajax(request):
        return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)
    return render(request, 'Assets/faculty_login.html', {'form': form})




@login_required
def home(request):
    form = FacultyLoginForm()
    return render(request, 'Assets/home.html', {'form': form})




# from django.shortcuts import render, redirect, get_object_or_404
# from django.contrib.auth.forms import UserCreationForm
# from django.contrib.auth.decorators import login_required
# from django.http import HttpResponse
# from .forms import AssetForm, ExcelUploadForm
# from .models import Asset, Company, Student
# import pandas as pd
# import os

# EXCEL_PATH = r"C:\Users\abhis\Downloads\Learnmore placemnet Student Data.xlsx"

# @login_required
# def index(request):
#     if request.user.is_authenticated:
#         return redirect('home')
#     else:
#         return redirect('login')


# def register(request):
#     if request.method == 'POST':
#         form = UserCreationForm(request.POST)
#         if form.is_valid():
#             form.save()
#             return redirect('login')
#     else:
#         form = UserCreationForm()
#     return render(request, 'Assets/register.html', {'form': form})


# @login_required
# def home(request):
#     return render(request, 'Assets/home.html')


# @login_required
# def add_asset(request, asset_type):
#     if request.method == 'POST':
#         form = AssetForm(request.POST, request.FILES)
#         if form.is_valid():
#             asset = form.save(commit=False)
#             asset.asset_type = asset_type
#             asset.save()
#             return redirect('registered_assets')
#     else:
#         form = AssetForm()
#     return render(request, 'Assets/add_asset.html', {'form': form, 'asset_type': asset_type})


# @login_required
# def registered_assets(request):
#     assets = Asset.objects.all()
#     return render(request, 'Assets/registered_assets.html', {'assets': assets})


# @login_required
# def edit_asset(request, pk):
#     asset = get_object_or_404(Asset, pk=pk)
#     if request.method == 'POST':
#         form = AssetForm(request.POST, request.FILES, instance=asset)
#         if form.is_valid():
#             form.save()
#             return redirect('registered_assets')
#     else:
#         form = AssetForm(instance=asset)
#     return render(request, 'Assets/add_asset.html', {'form': form, 'asset_type': asset.asset_type})


# @login_required
# def delete_asset(request, pk):
#     asset = get_object_or_404(Asset, pk=pk)
#     if request.method == 'POST':
#         asset.delete()
#         return redirect('registered_assets')
#     return render(request, 'Assets/delete_confirm.html', {'asset': asset})


# @login_required
# def placements(request):
#     selected_company = request.GET.get('company', 'DITOZ SOLUTIONS PVT LTD')
#     companies, students = [], []

#     if os.path.exists(EXCEL_PATH):
#         try:
#             df = pd.read_excel(EXCEL_PATH, engine='openpyxl', header=1)
#             df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')

#             # Normalize company values and get the list for dropdown/filtering
#             if 'company' in df.columns:
#                 df['company'] = df['company'].astype(str).str.strip().str.upper()
#                 companies = df['company'].dropna().unique().tolist()
#             elif 'company_name' in df.columns:
#                 df['company_name'] = df['company_name'].astype(str).str.strip().str.upper()
#                 df['company'] = df['company_name']
#                 companies = df['company_name'].dropna().unique().tolist()
#             else:
#                 df['company'] = ''

#             companies = [str(c) for c in companies]

#             filter_company = selected_company.strip().upper()
#             filtered_df = df[df['company'] == filter_company]

#             columns = [
#                 'shortlisted_candidate_name',
#                 'contact_number',
#                 'email_id',
#                 'highest_alification',           # Keep typo as per Excel
#                 'graduation_percentacge',        # Keep typo as per Excel
#                 'passes_out_year',
#                 'course_undergone_in_learnmore_technologies',
#                 'attended_interview',
#                 'first_round',
#                 'second_round',
#                 'final_round',
#                 'company'  # Include company column for display
#             ]

#             existing_columns = [col for col in columns if col in filtered_df.columns]
#             students = filtered_df[existing_columns].to_dict(orient='records')

#         except Exception as e:
#             print(f"Error reading/filtering Excel file: {e}")

#     return render(request, 'Assets/all_placements.html', {
#         'students': students,
#         'selected_company': selected_company,
#         'companies': companies,
#     })


# @login_required
# def upload_students(request):
#     if request.method == 'POST':
#         form = ExcelUploadForm(request.POST, request.FILES)
#         if form.is_valid():
#             df = pd.read_excel(request.FILES['file'], engine='openpyxl', header=1)
#             df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
#             for _, row in df.iterrows():
#                 company_name = row.get('company') or row.get('company_name') or ''
#                 company_obj, _ = Company.objects.get_or_create(name=company_name)
#                 Student.objects.create(
#                     shortlisted_candidate_name=row.get('shortlisted_candidate_name', ''),
#                     contact_number=row.get('contact_number', ''),
#                     email_id=row.get('email_id', ''),
#                     highest_qualification=row.get('highest_alification', ''),
#                     graduating_percentage=row.get('graduation_percentacge'),
#                     pass_out_year=row.get('passes_out_year'),
#                     course_undergone_in_learnmore_technologies=row.get('course_undergone_in_learnmore_technologies', ''),
#                     attended_interview=row.get('attended_interview', False),
#                     first_round=row.get('first_round', False),
#                     second_round=row.get('second_round', False),
#                     final_round=row.get('final_round', False),
#                     company=company_obj
#                 )
#             return redirect('assets:placements')
#     else:
#         form = ExcelUploadForm()
#     return render(request, 'Assets/upload.html', {'form': form})


# @login_required
# def download_students(request):
#     company_name = request.GET.get('company', 'DITOZ SOLUTIONS PVT LTD')
#     if not os.path.exists(EXCEL_PATH):
#         return redirect('assets:placements')
#     try:
#         df = pd.read_excel(EXCEL_PATH, engine='openpyxl', header=1)
#         df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
#         df['company'] = df['company'].astype(str).str.strip().str.upper()
#         company_filter = company_name.strip().upper()
#         company_df = df[df['company'] == company_filter] if 'company' in df.columns else df
#     except Exception as e:
#         print(f"Error downloading Excel: {e}")
#         return redirect('assets:placements')

#     response = HttpResponse(
#         content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
#     )
#     response['Content-Disposition'] = f'attachment; filename="{company_name}_students.xlsx"'
#     company_df.to_excel(response, index=False)
#     return response


# @login_required
# def update_student_excel(request, student_id):
#     if request.method == 'POST':
#         try:
#             df = pd.read_excel(EXCEL_PATH, engine='openpyxl', header=1)
#             df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
#             if 'id' in df.columns:
#                 idx = df[df['id'] == student_id].index[0]
#                 for field in request.POST:
#                     if field in df.columns:
#                         df.at[idx, field] = request.POST[field]
#                 df.to_excel(EXCEL_PATH, index=False)
#         except Exception as e:
#             print(f"Error updating Excel file: {e}")
#         return redirect('assets:placements')
#     else:
#         pass


@login_required
@faculty_required
def admin_dashboard(request):
    total_students = Student.objects.count()
    total_companies = Company.objects.count()
    total_assets = Asset.objects.count()
    total_expenses = Expense.objects.count()
    total_expense_amount = Expense.objects.aggregate(total=Sum('amount'))['total'] or 0
    pending_expenses_count = Expense.objects.filter(approval_status='PENDING').count()
    total_events = CompanyEvent.objects.count()
    total_portals = PortalLink.objects.count()
    
    recent_students = Student.objects.all().order_by('-id')[:5]
    recent_events = CompanyEvent.objects.all().order_by('-created_at')[:5]
    recent_expenses = Expense.objects.all().order_by('-id')[:5]

    return render(request, 'Assets/admin_dashboard.html', {
        'total_students': total_students,
        'total_companies': total_companies,
        'total_assets': total_assets,
        'total_expenses': total_expenses,
        'total_expense_amount': total_expense_amount,
        'pending_expenses_count': pending_expenses_count,
        'total_events': total_events,
        'total_portals': total_portals,
        'recent_students': recent_students,
        'recent_events': recent_events,
        'recent_expenses': recent_expenses,
    })


DEFAULT_SYSTEM_ROLES = [
    ('Admin', 'Full system administrator'),
    ('HR', 'Human resources and placement coordination'),
    ('Trainer', 'Technical or career training faculty'),
    ('Developer', 'Software and portal development staff'),
    ('Accountant', 'Expense tracking and approvals'),
    ('Telecaller', 'Candidate outreach and call logs'),
    ('Intern', 'Standard employee / intern workspace access'),
]


def _ensure_default_roles():
    if not CustomRole.objects.exists():
        for name, desc in DEFAULT_SYSTEM_ROLES:
            CustomRole.objects.get_or_create(name=name, defaults={'description': desc})
    return CustomRole.objects.all().order_by('name')


def _sync_user_profile(user, role_name=None, department=None, employee_id=None):
    profile, _ = UserProfile.objects.get_or_create(user=user)
    if role_name is not None:
        cleaned_role = role_name.strip() or 'Intern'
        profile.role = cleaned_role
        profile.custom_role = CustomRole.objects.filter(name=cleaned_role).first()
    if department is not None:
        profile.department = department.strip()
    if employee_id is not None:
        profile.employee_id = employee_id.strip()
    profile.save()
    return profile


def _validate_password_pair(password, confirm_password=None, min_len=6):
    if not password:
        return "Password is required."
    if len(password) < min_len:
        return f"Password must be at least {min_len} characters long."
    if confirm_password is not None and password != confirm_password:
        return "Password and confirmation password do not match."
    return None


@login_required
@faculty_required
def manage_users(request):
    roles = _ensure_default_roles()

    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        new_role = request.POST.get('role', '').strip()
        new_dept = request.POST.get('department')
        new_emp_id = request.POST.get('employee_id')

        if user_id and new_role:
            u = get_object_or_404(User, id=user_id)
            _sync_user_profile(
                u,
                role_name=new_role,
                department=new_dept if new_dept is not None else None,
                employee_id=new_emp_id if new_emp_id is not None else None,
            )
            messages.success(request, f"User '{u.username}' role updated to {new_role}.")
            return redirect('manage_users')

    all_users_qs = User.objects.select_related('profile').order_by('-id')
    for u in all_users_qs:
        if not hasattr(u, 'profile'):
            default_role = 'Admin' if (u.is_superuser or u.username == 'admin') else 'Intern'
            _sync_user_profile(u, role_name=default_role)

    search_q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', 'all').strip().lower()

    users = User.objects.select_related('profile').order_by('-id')
    if search_q:
        users = users.filter(
            Q(username__icontains=search_q) |
            Q(email__icontains=search_q) |
            Q(first_name__icontains=search_q) |
            Q(last_name__icontains=search_q) |
            Q(profile__employee_id__icontains=search_q) |
            Q(profile__department__icontains=search_q) |
            Q(profile__role__icontains=search_q)
        )
    if status_filter == 'active':
        users = users.filter(is_active=True)
    elif status_filter == 'inactive':
        users = users.filter(is_active=False)

    pending_resets = (
        PasswordResetRequest.objects
        .filter(status='PENDING')
        .select_related('user', 'user__profile')
        .order_by('-requested_at')
    )

    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    inactive_users = total_users - active_users

    return render(request, 'Assets/manage_users.html', {
        'users': users,
        'roles': roles,
        'pending_resets': pending_resets,
        'pending_reset_count': pending_resets.count(),
        'total_users': total_users,
        'active_users': active_users,
        'inactive_users': inactive_users,
        'search_q': search_q,
        'status_filter': status_filter,
    })


def _find_docgen_employee_for_user(user):
    profile, _ = UserProfile.objects.get_or_create(user=user)
    if profile.docgen_employee:
        return profile.docgen_employee, True

    matched = None
    if profile.employee_id:
        matched = DocEmployee.objects.filter(employee_id__iexact=profile.employee_id.strip()).first()
    if not matched and user.email:
        matched = DocEmployee.objects.filter(email__iexact=user.email.strip()).first()
    if not matched:
        matched = DocEmployee.objects.filter(name__iexact=user.username.strip()).first()
    return matched, False


def _build_employee_360_context(target_user=None, doc_employee=None, is_explicit_link=False):
    profile = None
    assigned_assets = []
    expenses = []
    total_expense_amount = 0
    pending_expense_count = 0
    call_recordings_count = 0

    if target_user:
        profile, _ = UserProfile.objects.get_or_create(user=target_user)
        if doc_employee is None:
            doc_employee, is_explicit_link = _find_docgen_employee_for_user(target_user)

        assigned_assets = list(Asset.objects.filter(assigned_to=target_user).order_by('-id'))
        expenses_qs = Expense.objects.filter(
            Q(created_by=target_user) | Q(name__iexact=target_user.username)
        ).distinct().order_by('-date', '-id')
        expenses = list(expenses_qs)
        total_expense_amount = expenses_qs.aggregate(total=Sum('amount'))['total'] or 0
        pending_expense_count = expenses_qs.filter(approval_status='PENDING').count()
        call_recordings_count = CallRecording.objects.filter(
            Q(telecaller=target_user) | Q(telecaller_name__iexact=target_user.username)
        ).distinct().count()

    offer_letters = list(
        doc_employee.offer_letters.select_related('company').order_by('-letter_date', '-id')
    ) if doc_employee else []
    payslips = list(
        doc_employee.payslips.select_related('company').order_by('-pay_period_year', '-id')
    ) if doc_employee else []
    total_net_paid = sum((p.net_payable for p in payslips), 0)

    available_assets = (
        Asset.objects.select_related('assigned_to')
        .exclude(assigned_to=target_user)
        .order_by('-id')
        if target_user
        else Asset.objects.none()
    )

    return {
        'target_user': target_user,
        'profile': profile,
        'doc_employee': doc_employee,
        'is_explicit_link': is_explicit_link,
        'assigned_assets': assigned_assets,
        'available_assets': available_assets,
        'offer_letters': offer_letters,
        'payslips': payslips,
        'total_net_paid': total_net_paid,
        'expenses': expenses,
        'total_expense_amount': total_expense_amount,
        'pending_expense_count': pending_expense_count,
        'call_recordings_count': call_recordings_count,
        'all_doc_employees': DocEmployee.objects.all().order_by('name'),
        'all_portal_users': User.objects.select_related('profile').order_by('username'),
    }


@login_required
@faculty_required
def employee_360(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    profile, _ = UserProfile.objects.get_or_create(user=target_user)

    if request.method == 'POST':
        action = (request.POST.get('action') or '').strip()

        if action == 'link_docgen':
            emp_id = (request.POST.get('docgen_employee_id') or '').strip()
            if not emp_id:
                profile.docgen_employee = None
                profile.save()
                messages.info(request, f"Unlinked payroll staff record from '{target_user.username}'.")
            else:
                doc_emp = get_object_or_404(DocEmployee, pk=emp_id)
                existing_holder = UserProfile.objects.filter(docgen_employee=doc_emp).exclude(pk=profile.pk).first()
                if existing_holder:
                    messages.error(
                        request,
                        f"Payroll record '{doc_emp.name} ({doc_emp.employee_id})' is already linked to '{existing_holder.user.username}'.",
                    )
                else:
                    profile.docgen_employee = doc_emp
                    if not profile.employee_id and doc_emp.employee_id:
                        profile.employee_id = doc_emp.employee_id
                    profile.save()
                    messages.success(
                        request,
                        f"Linked '{target_user.username}' to payroll staff '{doc_emp.name} ({doc_emp.employee_id})'.",
                    )
            return redirect('employee_360', pk=target_user.pk)

        if action == 'assign_asset':
            asset_pk = (request.POST.get('asset_id') or '').strip()
            if asset_pk:
                asset = get_object_or_404(Asset, pk=asset_pk)
                asset.assigned_to = target_user
                asset.save()
                messages.success(request, f"Assigned '{asset.name} ({asset.serial_no})' to '{target_user.username}'.")
            return redirect('employee_360', pk=target_user.pk)

        if action == 'unassign_asset':
            asset_pk = (request.POST.get('asset_id') or '').strip()
            if asset_pk:
                asset = get_object_or_404(Asset, pk=asset_pk)
                if asset.assigned_to_id == target_user.pk:
                    asset.assigned_to = None
                    asset.save()
                    messages.info(request, f"Unassigned '{asset.name} ({asset.serial_no})' from '{target_user.username}'.")
            return redirect('employee_360', pk=target_user.pk)

    context = _build_employee_360_context(target_user=target_user)
    return render(request, 'Assets/employee_360.html', context)


@login_required
@faculty_required
def employee_360_by_docgen(request, emp_pk):
    doc_emp = get_object_or_404(DocEmployee, pk=emp_pk)

    if request.method == 'POST' and request.POST.get('action') == 'link_portal_user':
        portal_user_id = (request.POST.get('portal_user_id') or '').strip()
        if portal_user_id:
            portal_user = get_object_or_404(User, pk=portal_user_id)
            profile, _ = UserProfile.objects.get_or_create(user=portal_user)
            profile.docgen_employee = doc_emp
            if not profile.employee_id and doc_emp.employee_id:
                profile.employee_id = doc_emp.employee_id
            profile.save()
            messages.success(request, f"Linked '{portal_user.username}' to '{doc_emp.name}'.")
            return redirect('employee_360', pk=portal_user.pk)

    linked_profile = getattr(doc_emp, 'portal_profile', None)
    if linked_profile:
        return redirect('employee_360', pk=linked_profile.user_id)

    matched_user = None
    if doc_emp.employee_id:
        p_hit = UserProfile.objects.select_related('user').filter(employee_id__iexact=doc_emp.employee_id).first()
        if p_hit:
            matched_user = p_hit.user
    if not matched_user and doc_emp.email:
        matched_user = User.objects.filter(email__iexact=doc_emp.email).first()
    if not matched_user:
        matched_user = User.objects.filter(username__iexact=doc_emp.name).first()

    if matched_user:
        return redirect('employee_360', pk=matched_user.pk)

    context = _build_employee_360_context(target_user=None, doc_employee=doc_emp, is_explicit_link=False)
    return render(request, 'Assets/employee_360.html', context)


@login_required
@faculty_required
def create_user_account(request):
    roles = _ensure_default_roles()

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()
        confirm_password = request.POST.get('confirm_password')
        if confirm_password is not None:
            confirm_password = confirm_password.strip()
        role = request.POST.get('role', 'Intern').strip() or 'Intern'
        department = request.POST.get('department', '').strip()
        employee_id = request.POST.get('employee_id', '').strip()

        pwd_err = _validate_password_pair(password, confirm_password)
        if not username:
            messages.error(request, "Username is required.")
        elif pwd_err:
            messages.error(request, pwd_err)
        elif User.objects.filter(username__iexact=username).exists():
            messages.error(request, f"Username '{username}' is already taken.")
        else:
            user = User.objects.create_user(username=username, email=email, password=password)
            _sync_user_profile(user, role_name=role, department=department, employee_id=employee_id)
            messages.success(request, f"Employee account '{username}' ({role}) created successfully!")
            return redirect('manage_users')

    return render(request, 'Assets/create_user.html', {'roles': roles})


@login_required
@faculty_required
def edit_user_account(request, pk):
    u = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        new_username = request.POST.get('username', '').strip()
        new_email = request.POST.get('email', '').strip()
        new_role = request.POST.get('role', '').strip() or 'Intern'
        new_department = request.POST.get('department', '').strip()
        new_employee_id = request.POST.get('employee_id', '').strip()
        make_active = request.POST.get('is_active') == 'on'

        is_primary_admin = u.is_superuser or u.username == 'admin'
        if not new_username:
            messages.error(request, "Username cannot be empty.")
            return redirect('manage_users')

        if is_primary_admin and new_username != u.username:
            messages.error(request, "Primary Admin username cannot be renamed.")
            return redirect('manage_users')

        if User.objects.filter(username__iexact=new_username).exclude(pk=u.pk).exists():
            messages.error(request, f"Username '{new_username}' is already in use by another employee.")
            return redirect('manage_users')

        if not is_primary_admin and u.pk != request.user.pk:
            u.is_active = make_active
        else:
            u.is_active = True

        u.username = new_username
        u.email = new_email
        u.save()
        _sync_user_profile(u, role_name=new_role, department=new_department, employee_id=new_employee_id)
        messages.success(request, f"Employee '{u.username}' profile and credentials updated.")
    return redirect('manage_users')


@login_required
@faculty_required
def admin_reset_user_password(request, pk):
    u = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        new_password = request.POST.get('new_password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()
        pwd_err = _validate_password_pair(new_password, confirm_password)
        if pwd_err:
            messages.error(request, f"Password reset failed for '{u.username}': {pwd_err}")
            return redirect('manage_users')

        u.set_password(new_password)
        u.save()
        if u.pk == request.user.pk:
            update_session_auth_hash(request, u)

        PasswordResetRequest.objects.filter(user=u, status='PENDING').update(
            status='RESOLVED',
            resolved_at=timezone.now(),
            resolved_by=request.user,
        )
        messages.success(request, f"Password for '{u.username}' has been reset successfully.")
    return redirect('manage_users')


@login_required
@faculty_required
def toggle_user_status(request, pk):
    u = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        if u.is_superuser or u.username == 'admin' or u.pk == request.user.pk:
            messages.error(request, "Primary Admin and your own active account cannot be deactivated.")
        else:
            u.is_active = not u.is_active
            u.save()
            state_label = "activated" if u.is_active else "deactivated"
            messages.success(request, f"Account '{u.username}' has been {state_label}.")
    return redirect('manage_users')


@login_required
@faculty_required
def dismiss_password_reset(request, pk):
    req_obj = get_object_or_404(PasswordResetRequest, pk=pk)
    if request.method == 'POST':
        req_obj.status = 'DISMISSED'
        req_obj.resolved_at = timezone.now()
        req_obj.resolved_by = request.user
        req_obj.save()
        messages.info(request, f"Dismissed password reset request for '{req_obj.user.username}'.")
    return redirect('manage_users')


@login_required
def delete_user_account(request, pk):
    if not request.session.get('is_faculty'):
        messages.error(request, "You need faculty access to view this page.")
        return redirect('home')
    u = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        u_name = u.username
        if u.is_superuser or u.username == 'admin' or u.pk == request.user.pk:
            messages.error(request, "Primary Admin or currently signed-in account cannot be deleted.")
        else:
            u.delete()
            messages.success(request, f"User account '{u_name}' deleted.")
        return redirect('manage_users')
    return redirect('manage_users')


@login_required
def change_own_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Your password has been updated successfully.")
            return redirect('home')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'Assets/change_password.html', {'form': form})


def forgot_password(request):
    if request.user.is_authenticated:
        return redirect('change_own_password')

    submitted = False
    matched_username = ''
    if request.method == 'POST':
        identifier = request.POST.get('identifier', '').strip()
        note = request.POST.get('note', '').strip()

        if not identifier:
            messages.error(request, "Please enter your Username, Email, or Employee ID.")
        else:
            user = (
                User.objects.filter(
                    Q(username__iexact=identifier) |
                    Q(email__iexact=identifier) |
                    Q(profile__employee_id__iexact=identifier) |
                    Q(first_name__iexact=identifier)
                )
                .distinct()
                .first()
            )
            if not user:
                messages.error(
                    request,
                    f"No employee account found matching '{identifier}'. Please check your exact Username or Employee ID and try again.",
                )
            else:
                existing_req = PasswordResetRequest.objects.filter(user=user, status='PENDING').first()
                if existing_req:
                    if note:
                        existing_req.note = note
                        existing_req.save()
                else:
                    PasswordResetRequest.objects.create(user=user, note=note)
                matched_username = user.username
                submitted = True

    return render(request, 'Assets/forgot_password.html', {
        'submitted': submitted,
        'matched_username': matched_username,
    })


@login_required
@faculty_required
def manage_roles(request):
    if request.method == 'POST':
        role_name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()

        if role_name:
            cr, created = CustomRole.objects.get_or_create(name=role_name)
            if created:
                cr.description = description
                cr.save()
                messages.success(request, f"New Role '{role_name}' created successfully!")
            else:
                messages.error(request, f"Role '{role_name}' already exists.")
            return redirect('manage_roles')

    roles = CustomRole.objects.all().order_by('name')
    return render(request, 'Assets/manage_roles.html', {'roles': roles})


@login_required
@faculty_required
def delete_role(request, pk):
    role = get_object_or_404(CustomRole, pk=pk)
    if request.method == 'POST':
        r_name = role.name
        role.delete()
        messages.success(request, f"Role '{r_name}' removed.")
        return redirect('manage_roles')
    return redirect('manage_roles')


@login_required
def update_candidate_stage(request, pk):
    """Update a candidate application's interview stage, linked CompanyEvent drive, or follow-up reminder."""
    if not _is_portal_admin(request):
        messages.error(request, "You need faculty/admin access to update candidate pipeline stages.")
        return redirect('placement_detail', student_id=pk)

    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        new_stage = (request.POST.get('pipeline_stage') or '').strip().upper()
        if new_stage in Student.PIPELINE_ORDER:
            student.set_pipeline_stage(new_stage)

        if 'drive_event' in request.POST:
            drive_id = (request.POST.get('drive_event') or '').strip()
            student.drive_event = CompanyEvent.objects.filter(pk=drive_id).first() if drive_id else None

        if 'follow_up_date' in request.POST:
            student.follow_up_date = _parse_optional_date(request.POST.get('follow_up_date'))

        if 'follow_up_note' in request.POST:
            student.follow_up_note = (request.POST.get('follow_up_note') or '').strip()

        student.save()
        messages.success(request, f"Updated pipeline status for {student.shortlisted_candidate_name}.")

    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('placement_detail', student_id=student.id)


@csrf_exempt
def upload_call_recording_api(request):
    """
    REST API endpoint for Android Call Recorder App.
    Accepts POST request with multipart/form-data:
    - telecaller_username / telecaller
    - phone_number
    - candidate_name (optional)
    - call_type (OUTGOING / INCOMING / MISSED)
    - outcome (optional: INTERESTED / CALLBACK_SCHEDULED / NOT_REACHABLE)
    - next_follow_up_date (optional: YYYY-MM-DD)
    - student_id (optional)
    - duration_seconds / duration
    - audio_file (.m4a / .mp3 / .wav)
    - notes (optional)
    """
    if request.method == 'POST':
        telecaller_username = request.POST.get('telecaller_username') or request.POST.get('telecaller') or 'Mobile Telecaller'
        phone_number = request.POST.get('phone_number') or request.POST.get('phone') or 'Unknown'
        candidate_name = request.POST.get('candidate_name') or request.POST.get('candidate') or ''
        call_type = (request.POST.get('call_type') or 'OUTGOING').upper()
        outcome = (request.POST.get('outcome') or '').strip().upper()
        valid_outcomes = {c[0] for c in CallRecording.OUTCOME_CHOICES}
        if outcome not in valid_outcomes:
            outcome = ''
        next_follow_up_date = _parse_optional_date(request.POST.get('next_follow_up_date'))

        try:
            duration_seconds = int(request.POST.get('duration_seconds') or request.POST.get('duration') or 0)
        except ValueError:
            duration_seconds = 0
            
        notes = request.POST.get('notes', '')
        audio_file = request.FILES.get('audio_file') or request.FILES.get('file')

        if not audio_file:
            return JsonResponse({'status': 'error', 'message': 'No audio file uploaded'}, status=400)

        # Resolve telecaller user if exists
        telecaller_user = User.objects.filter(username__iexact=telecaller_username).first()

        # Resolve linked Student record if student_id or phone matches
        student_id = request.POST.get('student_id')
        matched_student = Student.objects.filter(pk=student_id).first() if student_id else None
        if not matched_student and phone_number:
            matched_student = _match_student_by_phone(phone_number)
        if not candidate_name and matched_student:
            candidate_name = matched_student.shortlisted_candidate_name

        recording = CallRecording.objects.create(
            telecaller=telecaller_user,
            telecaller_name=telecaller_username,
            student=matched_student,
            candidate_name=candidate_name or 'Candidate',
            phone_number=phone_number,
            call_type=call_type if call_type in ['OUTGOING', 'INCOMING', 'MISSED'] else 'OUTGOING',
            outcome=outcome,
            next_follow_up_date=next_follow_up_date,
            duration_seconds=duration_seconds,
            audio_file=audio_file,
            notes=notes
        )

        return JsonResponse({
            'status': 'success',
            'message': 'Call recording uploaded successfully',
            'recording_id': recording.id,
            'file_url': recording.audio_file.url
        })
    
    return JsonResponse({'status': 'error', 'message': 'Only POST method allowed'}, status=405)


@login_required
def call_recordings_hub(request):
    is_admin = _is_portal_admin(request)
    
    # Non-admin users see only their own recordings
    if is_admin:
        recordings_qs = CallRecording.objects.select_related('student').all().order_by('-id')
    else:
        recordings_qs = CallRecording.objects.select_related('student').filter(telecaller=request.user).order_by('-id')

    # Search & Filter
    search_q = request.GET.get('q', '').strip()
    telecaller_filter = request.GET.get('telecaller', '').strip()
    outcome_filter = request.GET.get('outcome', '').strip().upper()

    if search_q:
        recordings_qs = recordings_qs.filter(
            Q(phone_number__icontains=search_q) |
            Q(candidate_name__icontains=search_q) |
            Q(telecaller_name__icontains=search_q) |
            Q(notes__icontains=search_q)
        )
    
    if telecaller_filter:
        recordings_qs = recordings_qs.filter(telecaller_name__iexact=telecaller_filter)

    valid_outcomes = {c[0] for c in CallRecording.OUTCOME_CHOICES}
    if outcome_filter in valid_outcomes:
        recordings_qs = recordings_qs.filter(outcome=outcome_filter)
    elif outcome_filter == 'UNTAGGED':
        recordings_qs = recordings_qs.filter(outcome='')
    else:
        outcome_filter = ''

    # Statistics
    total_recordings = recordings_qs.count()
    total_seconds = recordings_qs.aggregate(total=Sum('duration_seconds'))['total'] or 0
    total_minutes = round(total_seconds / 60, 1)
    today = timezone.localdate()
    callbacks_due_count = recordings_qs.filter(
        Q(outcome='CALLBACK_SCHEDULED') | Q(next_follow_up_date__isnull=False)
    ).count()
    
    # Active telecallers list for filter dropdown
    active_telecallers = CallRecording.objects.values_list('telecaller_name', flat=True).distinct()

    # Resolve matched student profile link on rows without explicit student FK
    students_by_phone = {}
    for st in Student.objects.all().only('id', 'contact_number', 'shortlisted_candidate_name'):
        norm = _normalize_phone(st.contact_number)
        if norm and norm not in students_by_phone:
            students_by_phone[norm] = st

    recordings_list = list(recordings_qs)
    for rec in recordings_list:
        if rec.student_id:
            rec.matched_student = rec.student
        else:
            rec.matched_student = students_by_phone.get(_normalize_phone(rec.phone_number))

    return render(request, 'Assets/call_recordings.html', {
        'recordings': recordings_list,
        'total_recordings': total_recordings,
        'total_minutes': total_minutes,
        'callbacks_due_count': callbacks_due_count,
        'active_telecallers': active_telecallers,
        'outcome_choices': CallRecording.OUTCOME_CHOICES,
        'outcome_filter': outcome_filter,
        'is_admin': is_admin,
        'search_q': search_q,
        'telecaller_filter': telecaller_filter,
        'today': today,
    })


@login_required
def update_call_outcome(request, pk):
    """Update a CallRecording's outcome tag, next follow-up date, notes, or linked candidate."""
    recording = get_object_or_404(CallRecording, pk=pk)
    is_admin = _is_portal_admin(request)
    if not is_admin and recording.telecaller_id != request.user.id:
        messages.error(request, "You do not have permission to update this call recording.")
        return redirect('call_recordings_hub')

    if request.method == 'POST':
        outcome = (request.POST.get('outcome') or '').strip().upper()
        valid_outcomes = {c[0] for c in CallRecording.OUTCOME_CHOICES}
        recording.outcome = outcome if outcome in valid_outcomes else ''
        recording.next_follow_up_date = _parse_optional_date(request.POST.get('next_follow_up_date'))
        if 'notes' in request.POST:
            recording.notes = (request.POST.get('notes') or '').strip()
        student_id = (request.POST.get('student_id') or '').strip()
        if student_id:
            stu = Student.objects.filter(pk=student_id).first()
            if stu:
                recording.student = stu
                if not recording.candidate_name or recording.candidate_name == 'Candidate':
                    recording.candidate_name = stu.shortlisted_candidate_name
        recording.save()
        messages.success(request, "Call outcome & follow-up date updated.")

    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('call_recordings_hub')


@login_required
def delete_call_recording(request, pk):
    recording = get_object_or_404(CallRecording, pk=pk)
    if request.method == 'POST':
        if recording.audio_file and os.path.exists(recording.audio_file.path):
            try:
                os.remove(recording.audio_file.path)
            except OSError:
                pass
        recording.delete()
        messages.success(request, "Call recording entry deleted successfully.")
    return redirect('call_recordings_hub')


def _parse_work_report_filters(request):
    today = timezone.localdate()
    period = (request.GET.get('period') or 'daily').strip().lower()
    if period not in ('daily', 'monthly'):
        period = 'daily'

    date_str = (request.GET.get('date') or today.isoformat()).strip()
    month_str = (request.GET.get('month') or today.strftime('%Y-%m')).strip()
    emp_filter = (request.GET.get('employee') or '').strip()

    from datetime import date as dt_date
    try:
        selected_date = dt_date.fromisoformat(date_str)
    except ValueError:
        selected_date = today
        date_str = today.isoformat()

    try:
        parts = month_str.split('-')
        sel_year, sel_month = int(parts[0]), int(parts[1])
        if not (1 <= sel_month <= 12):
            raise ValueError
    except (ValueError, IndexError):
        sel_year, sel_month = today.year, today.month
        month_str = today.strftime('%Y-%m')

    return {
        'today': today,
        'period': period,
        'date_str': date_str,
        'selected_date': selected_date,
        'month_str': month_str,
        'sel_year': sel_year,
        'sel_month': sel_month,
        'emp_filter': emp_filter,
    }


def _filtered_reports_and_attendance(request, filters):
    is_admin = _is_portal_admin(request)
    reports_qs = DailyWorkReport.objects.select_related('user').all()
    att_qs = AttendanceLog.objects.select_related('user').all()

    if not is_admin:
        reports_qs = reports_qs.filter(user=request.user)
        att_qs = att_qs.filter(user=request.user)
    elif filters['emp_filter'].isdigit():
        reports_qs = reports_qs.filter(user_id=int(filters['emp_filter']))
        att_qs = att_qs.filter(user_id=int(filters['emp_filter']))

    if filters['period'] == 'monthly':
        reports_qs = reports_qs.filter(
            report_date__year=filters['sel_year'],
            report_date__month=filters['sel_month'],
        )
        att_qs = att_qs.filter(
            work_date__year=filters['sel_year'],
            work_date__month=filters['sel_month'],
        )
    else:
        reports_qs = reports_qs.filter(report_date=filters['selected_date'])
        att_qs = att_qs.filter(work_date=filters['selected_date'])

    return is_admin, reports_qs, att_qs


@login_required
def work_reports_hub(request):
    filters = _parse_work_report_filters(request)
    is_admin, reports_qs, att_qs = _filtered_reports_and_attendance(request, filters)

    if request.method == 'POST':
        form = DailyWorkReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            if is_admin and (request.POST.get('target_user_id') or '').isdigit():
                report.user = get_object_or_404(User, pk=int(request.POST.get('target_user_id')))
            else:
                report.user = request.user
            report.save()
            messages.success(request, f"Work report task '{report.task_title}' logged ({report.hours_spent} hrs).")
            return redirect(f"{request.path}?period={filters['period']}&date={filters['date_str']}&month={filters['month_str']}")
    else:
        form = DailyWorkReportForm(initial={
            'report_date': filters['selected_date'],
            'blocker': 'None',
        })

    today_attendance = AttendanceLog.objects.filter(user=request.user, work_date=filters['today']).first()
    total_hours = reports_qs.aggregate(total=Sum('hours_spent'))['total'] or 0
    completed_count = reports_qs.filter(status='Completed').count()
    staff_users = User.objects.order_by('username') if is_admin else User.objects.filter(pk=request.user.pk)

    return render(request, 'Assets/work_reports.html', {
        'form': form,
        'reports': reports_qs,
        'attendance_logs': att_qs,
        'today_attendance': today_attendance,
        'total_hours': total_hours,
        'completed_count': completed_count,
        'is_admin': is_admin,
        'staff_users': staff_users,
        **filters,
    })


@login_required
def attendance_check_in(request):
    if request.method == 'POST':
        today = timezone.localdate()
        now_time = timezone.localtime().time().replace(second=0, microsecond=0)
        work_mode = (request.POST.get('work_mode') or 'OFFICE').strip().upper()
        if work_mode not in ('OFFICE', 'REMOTE', 'HYBRID', 'LEAVE'):
            work_mode = 'OFFICE'
        notes = (request.POST.get('notes') or '').strip()

        att, created = AttendanceLog.objects.get_or_create(
            user=request.user,
            work_date=today,
            defaults={'check_in': now_time, 'work_mode': work_mode, 'notes': notes},
        )
        if not created:
            if not att.check_in:
                att.check_in = now_time
            att.work_mode = work_mode
            if notes:
                att.notes = notes
            att.save()
            messages.success(request, f"Attendance updated for {today} ({att.get_work_mode_display()}).")
        else:
            messages.success(request, f"Checked in for {today} at {att.check_in.strftime('%I:%M %p')} ({att.get_work_mode_display()}).")
    return redirect('work_reports_hub')


@login_required
def attendance_check_out(request):
    if request.method == 'POST':
        today = timezone.localdate()
        now_time = timezone.localtime().time().replace(second=0, microsecond=0)
        att, _ = AttendanceLog.objects.get_or_create(
            user=request.user,
            work_date=today,
            defaults={'check_in': now_time, 'check_out': now_time, 'work_mode': 'OFFICE'},
        )
        att.check_out = now_time
        att.save()
        messages.success(request, f"Checked out for {today} at {att.check_out.strftime('%I:%M %p')} ({att.worked_hours} hrs).")
    return redirect('work_reports_hub')


@login_required
def delete_work_report(request, pk):
    report = get_object_or_404(DailyWorkReport, pk=pk)
    if report.user_id != request.user.pk and not _is_portal_admin(request):
        messages.error(request, "You can only delete your own work report entries.")
        return redirect('work_reports_hub')
    if request.method == 'POST':
        title = report.task_title
        report.delete()
        messages.success(request, f"Removed work report entry '{title}'.")
    return redirect('work_reports_hub')


@login_required
def export_work_reports(request):
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    filters = _parse_work_report_filters(request)
    is_admin, reports_qs, att_qs = _filtered_reports_and_attendance(request, filters)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Work Reports"

    headers = [
        "Date", "Day", "Employee", "Project / Module", "Task / Work Item",
        "Work Done Today / Details", "Task Type", "Priority",
        "Start Time", "End Time", "Hours Spent", "Status",
        "Blocker / Dependency", "Next Step / Plan for Tomorrow", "PR / Ticket / Reference Link",
    ]

    header_fill = PatternFill(start_color="4338CA", end_color="4338CA", fill_type="solid")
    alt_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    total_fill = PatternFill(start_color="EEF2FF", end_color="EEF2FF", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    body_font = Font(name="Calibri", size=10.5, color="1F2937")
    bold_font = Font(name="Calibri", size=10.5, bold=True, color="1E1B4B")
    thin = Side(style="thin", color="D1D5DB")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.append(headers)
    ws.row_dimensions[1].height = 26
    for col_i in range(1, len(headers) + 1):
        c = ws.cell(row=1, column=col_i)
        c.fill = header_fill
        c.font = header_font
        c.border = border
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    center_cols = {1, 2, 8, 9, 10, 11, 12}
    reports_list = list(reports_qs)
    for r_idx, rep in enumerate(reports_list, start=2):
        ws.append([
            rep.report_date.isoformat(),
            rep.day_name,
            rep.user.username,
            rep.project_module,
            rep.task_title,
            rep.work_done,
            rep.task_type,
            rep.priority,
            rep.start_time.strftime('%I:%M %p'),
            rep.end_time.strftime('%I:%M %p'),
            float(rep.hours_spent),
            rep.status,
            rep.blocker or "None",
            rep.next_step or "-",
            rep.reference_link or "-",
        ])
        ws.row_dimensions[r_idx].height = 38
        for col_i in range(1, len(headers) + 1):
            c = ws.cell(row=r_idx, column=col_i)
            c.font = body_font
            c.border = border
            if r_idx % 2 == 1:
                c.fill = alt_fill
            c.alignment = Alignment(
                horizontal="center" if col_i in center_cols else "left",
                vertical="top",
                wrap_text=True,
            )
            if col_i == 11:
                c.number_format = "0.00"

    total_row = len(reports_list) + 2
    ws.row_dimensions[total_row].height = 24
    for col_i in range(1, len(headers) + 1):
        c = ws.cell(row=total_row, column=col_i)
        c.fill = total_fill
        c.font = bold_font
        c.border = border
    ws.cell(row=total_row, column=1, value="TOTAL")
    ws.cell(row=total_row, column=5, value=f"{len(reports_list)} Tasks Logged")
    if reports_list:
        h_cell = ws.cell(row=total_row, column=11, value=f"=SUM(K2:K{len(reports_list) + 1})")
    else:
        h_cell = ws.cell(row=total_row, column=11, value=0.0)
    h_cell.number_format = "0.00"
    h_cell.alignment = Alignment(horizontal="center", vertical="center")

    widths = [12, 11, 16, 24, 28, 46, 16, 11, 12, 12, 13, 14, 22, 28, 28]
    for idx, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = w
    ws.freeze_panes = "A2"
    if reports_list:
        ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(reports_list) + 1}"

    # Second sheet: Attendance Summary
    ws_att = wb.create_sheet("Attendance")
    att_headers = ["Date", "Day", "Employee", "Work Mode", "Check In", "Check Out", "Worked Hours", "Notes"]
    ws_att.append(att_headers)
    ws_att.row_dimensions[1].height = 24
    for col_i in range(1, len(att_headers) + 1):
        c = ws_att.cell(row=1, column=col_i)
        c.fill = header_fill
        c.font = header_font
        c.border = border
        c.alignment = Alignment(horizontal="center", vertical="center")

    for r_idx, att in enumerate(att_qs, start=2):
        ws_att.append([
            att.work_date.isoformat(),
            att.work_date.strftime('%A'),
            att.user.username,
            att.get_work_mode_display(),
            att.check_in.strftime('%I:%M %p') if att.check_in else "-",
            att.check_out.strftime('%I:%M %p') if att.check_out else "-",
            float(att.worked_hours),
            att.notes or "-",
        ])
        for col_i in range(1, len(att_headers) + 1):
            c = ws_att.cell(row=r_idx, column=col_i)
            c.font = body_font
            c.border = border
            if col_i == 7:
                c.number_format = "0.00"

    for idx, w in enumerate([13, 12, 18, 16, 13, 13, 14, 30], start=1):
        ws_att.column_dimensions[get_column_letter(idx)].width = w
    ws_att.freeze_panes = "A2"

    suffix = filters['month_str'] if filters['period'] == 'monthly' else filters['date_str']
    filename = f"LMT_Work_Report_{filters['period']}_{suffix}.xlsx"
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response
