from django.shortcuts import render
from django.http import HttpResponseRedirect, JsonResponse
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import json
import jwt
from django.db.models import Count
from FacultyView.models import Student, Attendance, AttendanceSession, Course
from QR_Attendance_System.settings import SECRET_KEY
from datetime import timedelta

def index(request):
    students = Student.objects.all().order_by('s_roll')
    return render(request, "StudentView/StudentViewIndex.html", {'students': students})

def scanner_view(request):
    return render(request, "StudentView/qr_scanner.html")

def student_dashboard(request, student_roll):
    try:
        student = Student.objects.get(s_roll=student_roll)
        
        # Get all courses for student's year and branch
        courses = Course.objects.filter(
            year=student.s_year,
            branch=student.s_branch
        )
        
        # Calculate overall and course-wise attendance
        overall_attendance = student.get_attendance_percentage()
        
        course_attendance = []
        for course in courses:
            total_sessions = AttendanceSession.objects.filter(
                course=course,
                branch=student.s_branch,
                year=student.s_year,
                section=student.s_section
            ).count()
            
            attended_sessions = Attendance.objects.filter(
                student=student,
                session__course=course,
                session__branch=student.s_branch,
                session__year=student.s_year,
                session__section=student.s_section,
                present=True
            ).count()
            
            attendance_percentage = (attended_sessions / total_sessions * 100) if total_sessions > 0 else 0
            missed_classes = total_sessions - attended_sessions
            
            course_attendance.append({
                'course': course,
                'total_classes': total_sessions,
                'attended_classes': attended_sessions,
                'missed_classes': missed_classes,
                'attendance_percentage': round(attendance_percentage, 2)
            })

        context = {
            'student': student,
            'overall_attendance': round(overall_attendance, 2),
            'course_attendance': course_attendance,
        }
        
        return render(request, "StudentView/student_dashboard.html", context)
        
    except Student.DoesNotExist:
        return HttpResponseRedirect(reverse('StudentView:index'))

def add_manually_post(request):
    if request.method != 'POST':
        return HttpResponseRedirect(reverse('StudentView:index'))
    
    try:
        student_roll = request.POST.get("student-name")
        if not student_roll:
            return HttpResponseRedirect(reverse('StudentView:index'))
            
        student = Student.objects.get(s_roll=student_roll)
        return HttpResponseRedirect(reverse('StudentView:student_dashboard', args=[student_roll]))
    except Student.DoesNotExist:
        return HttpResponseRedirect(reverse('StudentView:index'))

def submitted(request):
    return render(request, "StudentView/Submitted.html")

@csrf_exempt
def verify_attendance(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid request method'})
    
    try:
        data = json.loads(request.body)
        token = data.get('token')
        student_roll = request.session.get('student_roll')  # Get student roll from session
        
        if not token or not student_roll:
            return JsonResponse({'success': False, 'message': 'Invalid request data'})
        
        try:
            # Verify and decode the token
            payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            
            # Check if token is expired (15 second validity)
            token_timestamp = payload.get('timestamp')
            current_time = timezone.now().timestamp()
            if current_time - token_timestamp > 15:
                return JsonResponse({'success': False, 'message': 'QR code has expired'})
            
            # Get the student and course from the token
            course_id = payload.get('course_id')
            student = Student.objects.get(s_roll=student_roll)
            
            # Check if attendance already marked
            if Attendance.objects.filter(
                student=student,
                course_id=course_id,
                date=timezone.now().date()
            ).exists():
                return JsonResponse({'success': False, 'message': 'Attendance already marked'})
            
            # Create attendance record
            Attendance.objects.create(
                student=student,
                course_id=course_id,
                date=timezone.now().date()
            )
            
            return JsonResponse({'success': True})
            
        except jwt.InvalidTokenError:
            return JsonResponse({'success': False, 'message': 'Invalid QR code'})
            
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'message': 'Invalid JSON data'})
    except Student.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Student not found'})
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})
