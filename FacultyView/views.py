from django.shortcuts import render
from django.http import HttpResponseRedirect, HttpResponse, JsonResponse
from django.urls import reverse
from django.db.models import Avg
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from datetime import timedelta, datetime
import qrcode
import json
import base64
from io import BytesIO
from .models import Student, Course, Branch, Section, Year, AttendanceSession, Attendance
from .utils import export_attendance_to_csv, export_attendance_to_excel
from .qr_utils import generate_qr_token, verify_qr_token
import qrcode
import socket
def qrgenerator():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))
    ip = s.getsockname()[0]

    link = f"http://{ip}:8000/add_manually"

    # Function to generate and display a QR code
    def generate_qr_code(link):
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(link)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        img.save("FacultyView/static/FacultyView/qrcode.png")

    generate_qr_code(link)


def faculty_view(request):
    if request.method == "POST":
        student_roll = request.POST["student_id"]
        try:
            student = Student.objects.get(s_roll=student_roll)
            # Get today's attendance session for this student
            today = timezone.now().date()
            attendance = Attendance.objects.filter(
                student=student,
                session__date=today,
                present=True
            ).first()
            
            if attendance:
                attendance.delete()
                
        except (Student.DoesNotExist, Attendance.DoesNotExist):
            pass
            
        return HttpResponseRedirect("/")

    else:
        qrgenerator()
        # Get all students present today
        today = timezone.now().date()
        present_students = Student.objects.filter(
            attendance__session__date=today,
            attendance__present=True
        ).distinct()
        
        return render(
            request,
            "FacultyView/FacultyViewIndex.html",
            {
                "students": present_students,
            },
        )


def add_manually(request):
    students = Student.objects.all().order_by("s_roll")
    courses = Course.objects.all().order_by("code")
    return render(
        request,
        "FacultyView/manual_attendance.html",
        {
            "students": students,
            "courses": courses,
        },
    )

def mark_attendance(request):
    if request.method == 'POST':
        student_ids = request.POST.getlist('student_ids')
        today = timezone.now().date()
        
        # Get student details to determine course and other details
        if student_ids:
            try:
                first_student = Student.objects.get(s_roll=student_ids[0])
                # Get or create a session for today
                # Use the first course for now (or implement course selection through another way)
                course = Course.objects.first()
                
                session_params = {
                    'date': today,
                    'course': course,
                    'branch': first_student.s_branch,
                    'section': first_student.s_section,
                    'year': first_student.s_year,
                    'faculty': 'Manual Entry'  # TODO: Add faculty authentication
                }
                
                # Try to get existing session for this course and class
                current_session = AttendanceSession.objects.filter(
                    date=today,
                    course=course,
                    branch=first_student.s_branch,
                    section=first_student.s_section,
                    year=first_student.s_year
                ).first()
                
                if not current_session:
                    # Create new session if none exists
                    current_session = AttendanceSession.objects.create(**session_params)
                
                # Mark attendance for all selected students
                for student_id in student_ids:
                    try:
                        student = Student.objects.get(s_roll=student_id)
                        # Create or update attendance record
                        Attendance.objects.update_or_create(
                            session=current_session,
                            student=student,
                            defaults={'present': True}
                        )
                    except Student.DoesNotExist:
                        continue
                        
            except Student.DoesNotExist:
                pass  # Handle case when no valid student ID is provided
        
        return HttpResponseRedirect(reverse('FacultyView:faculty_view'))

def generate_qr_image(data):
    """Generate QR code image and return as base64 string"""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    img_str = base64.b64encode(buffer.getvalue()).decode()
    return f"data:image/png;base64,{img_str}"

@csrf_exempt
def get_new_qr(request):
    """Generate a new QR code with a token"""
    token = generate_qr_token()
    qr_data = {
        'token': token,
        'timestamp': datetime.utcnow().isoformat()
    }
    qr_url = generate_qr_image(json.dumps(qr_data))
    return JsonResponse({'qr_url': qr_url})


def analytics_dashboard(request):
    # Get filter parameters
    course_id = request.GET.get('course')
    branch_id = request.GET.get('branch')
    year_id = request.GET.get('year')
    section_id = request.GET.get('section')
    
    # Parse dates if provided
    start_date = None
    end_date = None
    if request.GET.get('start_date'):
        try:
            start_date = datetime.strptime(request.GET.get('start_date'), '%Y-%m-%d').date()
        except ValueError:
            pass
    if request.GET.get('end_date'):
        try:
            end_date = datetime.strptime(request.GET.get('end_date'), '%Y-%m-%d').date()
        except ValueError:
            pass

    # Base queryset
    students = Student.objects.all()
    
    # Apply filters
    if branch_id:
        students = students.filter(s_branch_id=branch_id)
    if year_id:
        students = students.filter(s_year_id=year_id)
    if section_id:
        students = students.filter(s_section_id=section_id)

    # Calculate attendance stats
    attendance_data = []
    critical_attendance = []  # Below 50%
    low_attendance = []      # 50-64%
    threshold_attendance = [] # Exactly 65%
    warning_attendance = []  # 65-75%
    good_attendance = []     # 75-90%
    excellent_attendance = [] # Above 90%
    total_students = students.count()
    
    for student in students:
        course = Course.objects.get(id=course_id) if course_id else None
        attendance = student.get_attendance_percentage(
            course=course,
            start_date=start_date if start_date else None,
            end_date=end_date if end_date else None
        )
        student_data = {
            'student': student,
            'attendance': attendance
        }
        attendance_data.append(student_data)
        
        # Categorize students based on attendance
        if attendance < 50:
            critical_attendance.append(student_data)
        elif attendance < 65:
            low_attendance.append(student_data)
        elif attendance == 65:
            threshold_attendance.append(student_data)
        elif attendance <= 75:
            warning_attendance.append(student_data)
        elif attendance <= 90:
            good_attendance.append(student_data)
        else:
            excellent_attendance.append(student_data)

    # Calculate average attendance
    avg_attendance = sum(d['attendance'] for d in attendance_data) / len(attendance_data) if attendance_data else 0

    # Get total classes in the selected period
    classes_query = AttendanceSession.objects
    if course_id:
        classes_query = classes_query.filter(course_id=course_id)
    if branch_id:
        classes_query = classes_query.filter(branch_id=branch_id)
    if year_id:
        classes_query = classes_query.filter(year_id=year_id)
    if section_id:
        classes_query = classes_query.filter(section_id=section_id)
    if start_date:
        classes_query = classes_query.filter(date__gte=start_date)
    if end_date:
        classes_query = classes_query.filter(date__lte=end_date)
    
    total_classes = classes_query.count()

    # Prepare data for charts
    attendance_labels = [f"{d['student'].s_roll}" for d in attendance_data]
    attendance_values = [d['attendance'] for d in attendance_data]

    context = {
        'courses': Course.objects.all(),
        'branches': Branch.objects.all(),
        'years': Year.objects.all(),
        'sections': Section.objects.all(),
        'avg_attendance': avg_attendance,
        'total_students': total_students,
        'total_classes': total_classes,
        'attendance_categories': {
            'critical': {
                'students': sorted(critical_attendance, key=lambda x: x['attendance']),
                'count': len(critical_attendance),
                'label': 'Critical (Below 50%)',
                'class': 'critical'
            },
            'low': {
                'students': sorted(low_attendance, key=lambda x: x['attendance']),
                'count': len(low_attendance),
                'label': 'Low (50-64%)',
                'class': 'low'
            },
            'threshold': {
                'students': sorted(threshold_attendance, key=lambda x: x['attendance']),
                'count': len(threshold_attendance),
                'label': 'At Threshold (65%)',
                'class': 'threshold'
            },
            'warning': {
                'students': sorted(warning_attendance, key=lambda x: x['attendance']),
                'count': len(warning_attendance),
                'label': 'Warning (65-75%)',
                'class': 'warning'
            },
            'good': {
                'students': sorted(good_attendance, key=lambda x: x['attendance']),
                'count': len(good_attendance),
                'label': 'Good (75-90%)',
                'class': 'good'
            },
            'excellent': {
                'students': sorted(excellent_attendance, key=lambda x: x['attendance']),
                'count': len(excellent_attendance),
                'label': 'Excellent (Above 90%)',
                'class': 'excellent'
            }
        },
        'attendance_labels': attendance_labels,
        'attendance_data': attendance_values,
    }

    # Handle export requests
    export_format = request.GET.get('export')
    if export_format:
        course_id = request.GET.get('course')
        branch_id = request.GET.get('branch')
        year_id = request.GET.get('year')
        section_id = request.GET.get('section')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        course = Course.objects.get(id=course_id) if course_id else None
        branch = Branch.objects.get(id=branch_id) if branch_id else None
        year = Year.objects.get(id=year_id) if year_id else None
        section = Section.objects.get(id=section_id) if section_id else None
        
        filename_parts = ['attendance']
        if course:
            filename_parts.append(course.code)
        if branch:
            filename_parts.append(str(branch))
        if year:
            filename_parts.append(f'year{year}')
        if section:
            filename_parts.append(f'section{section}')
        filename_parts.append(datetime.now().strftime('%Y%m%d'))
        
        if export_format == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{"-".join(filename_parts)}.csv"'
            response.write(export_attendance_to_csv(
                course=course,
                start_date=start_date,
                end_date=end_date,
                branch=branch,
                year=year,
                section=section
            ).getvalue())
            return response
        
        elif export_format == 'excel':
            response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = f'attachment; filename="{"-".join(filename_parts)}.xlsx"'
            response.write(export_attendance_to_excel(
                course=course,
                start_date=start_date,
                end_date=end_date,
                branch=branch,
                year=year,
                section=section
            ).getvalue())
            return response
    
    return render(request, 'FacultyView/analytics_dashboard.html', context)
