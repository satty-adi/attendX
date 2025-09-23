import csv
import xlsxwriter
from io import BytesIO
from datetime import datetime
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.db.models import Count, Avg
from .models import Student, Course, AttendanceSession, Attendance

def send_low_attendance_notification(student, attendance_percentage, course=None):
    """
    Send email notification to student regarding low attendance
    """
    subject = 'Low Attendance Alert'
    context = {
        'student_name': f"{student.s_fname} {student.s_lname}",
        'attendance': round(attendance_percentage, 2),
        'course': course.name if course else "Overall",
        'minimum_required': 65
    }
    
    html_message = render_to_string('FacultyView/email/low_attendance_alert.html', context)
    plain_message = f"""
    Dear {context['student_name']},

    This is to inform you that your attendance is currently at {context['attendance']}% for {context['course']}, 
    which is below the minimum required attendance of {context['minimum_required']}%.

    Please ensure regular attendance to maintain the required percentage.

    Best regards,
    Academic Administration
    """
    
    if student.s_email:
        try:
            send_mail(
                subject=subject,
                message=plain_message,
                html_message=html_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[student.s_email],
                fail_silently=False,
            )
            return True
        except Exception as e:
            print(f"Failed to send email to {student.s_email}: {str(e)}")
            return False
    return False


def check_and_notify_low_attendance(min_percentage=65):
    """
    Check all students' attendance and send notifications for low attendance
    """
    students = Student.objects.all()
    notifications_sent = 0
    
    for student in students:
        # Check overall attendance
        attendance = student.get_attendance_percentage()
        if attendance < min_percentage:
            if send_low_attendance_notification(student, attendance):
                notifications_sent += 1
        
        # Check course-wise attendance
        for course in Course.objects.filter(year=student.s_year):
            course_attendance = student.get_attendance_percentage(course=course)
            if course_attendance < min_percentage:
                if send_low_attendance_notification(student, course_attendance, course):
                    notifications_sent += 1
    
    return notifications_sent


def export_attendance_to_csv(course=None, start_date=None, end_date=None, branch=None, year=None, section=None):
    """
    Export attendance data to CSV format
    """
    output = BytesIO()
    writer = csv.writer(output)
    
    # Write headers
    headers = ['Roll No', 'Name', 'Branch', 'Year', 'Section']
    if course:
        headers.append(f'Attendance % ({course.name})')
    else:
        headers.append('Overall Attendance %')
    headers.extend(['Total Classes', 'Classes Attended', 'Last Attendance'])
    
    writer.writerow(headers)
    
    # Get students
    students = Student.objects.all()
    if branch:
        students = students.filter(s_branch=branch)
    if year:
        students = students.filter(s_year=year)
    if section:
        students = students.filter(s_section=section)
    
    # Write data
    for student in students:
        attendance_percentage = student.get_attendance_percentage(
            course=course,
            start_date=start_date,
            end_date=end_date
        )
        
        # Get attendance details
        attendance_query = Attendance.objects.filter(student=student)
        if course:
            attendance_query = attendance_query.filter(session__course=course)
        if start_date:
            attendance_query = attendance_query.filter(session__date__gte=start_date)
        if end_date:
            attendance_query = attendance_query.filter(session__date__lte=end_date)
        
        total_classes = attendance_query.count()
        classes_attended = attendance_query.filter(present=True).count()
        last_attendance = attendance_query.order_by('-session__date').first()
        
        row = [
            student.s_roll,
            f"{student.s_fname} {student.s_lname}",
            student.s_branch,
            student.s_year,
            student.s_section,
            f"{attendance_percentage:.2f}%",
            total_classes,
            classes_attended,
            last_attendance.session.date if last_attendance else 'N/A'
        ]
        writer.writerow(row)
    
    output.seek(0)
    return output


def export_attendance_to_excel(course=None, start_date=None, end_date=None, branch=None, year=None, section=None):
    """
    Export attendance data to Excel format with multiple sheets and charts
    """
    output = BytesIO()
    workbook = xlsxwriter.Workbook(output)
    
    # Formats
    header_format = workbook.add_format({
        'bold': True,
        'align': 'center',
        'bg_color': '#4B0082',
        'font_color': 'white'
    })
    cell_format = workbook.add_format({'align': 'center'})
    percentage_format = workbook.add_format({'align': 'center', 'num_format': '0.00%'})
    date_format = workbook.add_format({'align': 'center', 'num_format': 'yyyy-mm-dd'})
    
    # Summary Sheet
    summary_sheet = workbook.add_worksheet('Summary')
    students = Student.objects.all()
    if branch:
        students = students.filter(s_branch=branch)
    if year:
        students = students.filter(s_year=year)
    if section:
        students = students.filter(s_section=section)
    
    # Write headers
    headers = ['Roll No', 'Name', 'Branch', 'Year', 'Section', 'Attendance %', 
              'Total Classes', 'Classes Attended', 'Last Attendance']
    for col, header in enumerate(headers):
        summary_sheet.write(0, col, header, header_format)
    
    # Write data
    for row, student in enumerate(students, start=1):
        attendance_percentage = student.get_attendance_percentage(
            course=course,
            start_date=start_date,
            end_date=end_date
        )
        
        # Get attendance details
        attendance_query = Attendance.objects.filter(student=student)
        if course:
            attendance_query = attendance_query.filter(session__course=course)
        if start_date:
            attendance_query = attendance_query.filter(session__date__gte=start_date)
        if end_date:
            attendance_query = attendance_query.filter(session__date__lte=end_date)
        
        total_classes = attendance_query.count()
        classes_attended = attendance_query.filter(present=True).count()
        last_attendance = attendance_query.order_by('-session__date').first()
        
        summary_sheet.write(row, 0, student.s_roll, cell_format)
        summary_sheet.write(row, 1, f"{student.s_fname} {student.s_lname}", cell_format)
        summary_sheet.write(row, 2, str(student.s_branch), cell_format)
        summary_sheet.write(row, 3, str(student.s_year), cell_format)
        summary_sheet.write(row, 4, str(student.s_section), cell_format)
        summary_sheet.write(row, 5, attendance_percentage/100, percentage_format)
        summary_sheet.write(row, 6, total_classes, cell_format)
        summary_sheet.write(row, 7, classes_attended, cell_format)
        if last_attendance:
            summary_sheet.write(row, 8, last_attendance.session.date, date_format)
        else:
            summary_sheet.write(row, 8, 'N/A', cell_format)
    
    # Adjust column widths
    for i, width in enumerate([15, 30, 15, 10, 10, 15, 15, 15, 15]):
        summary_sheet.set_column(i, i, width)
    
    # Add chart
    chart = workbook.add_chart({'type': 'column'})
    num_students = len(students)
    chart.add_series({
        'name': 'Attendance %',
        'categories': f'=Summary!$A$2:$A${num_students+1}',
        'values': f'=Summary!$F$2:$F${num_students+1}',
        'fill': {'color': '#4B0082'}
    })
    
    chart.set_title({'name': 'Student Attendance Percentages'})
    chart.set_x_axis({'name': 'Roll Numbers'})
    chart.set_y_axis({'name': 'Attendance %', 'min': 0, 'max': 1})
    
    summary_sheet.insert_chart('K2', chart)
    
    # Daily Report Sheet
    daily_sheet = workbook.add_worksheet('Daily Report')
    sessions = AttendanceSession.objects
    if course:
        sessions = sessions.filter(course=course)
    if branch:
        sessions = sessions.filter(branch=branch)
    if year:
        sessions = sessions.filter(year=year)
    if section:
        sessions = sessions.filter(section=section)
    if start_date:
        sessions = sessions.filter(date__gte=start_date)
    if end_date:
        sessions = sessions.filter(date__lte=end_date)
    
    sessions = sessions.order_by('date')
    
    # Write headers for daily report
    daily_sheet.write(0, 0, 'Date', header_format)
    daily_sheet.write(0, 1, 'Total Students', header_format)
    daily_sheet.write(0, 2, 'Present', header_format)
    daily_sheet.write(0, 3, 'Absent', header_format)
    daily_sheet.write(0, 4, 'Attendance %', header_format)
    
    for row, session in enumerate(sessions, start=1):
        total = Attendance.objects.filter(session=session).count()
        present = Attendance.objects.filter(session=session, present=True).count()
        
        daily_sheet.write(row, 0, session.date, date_format)
        daily_sheet.write(row, 1, total, cell_format)
        daily_sheet.write(row, 2, present, cell_format)
        daily_sheet.write(row, 3, total - present, cell_format)
        if total > 0:
            daily_sheet.write(row, 4, present/total, percentage_format)
        else:
            daily_sheet.write(row, 4, 'N/A', cell_format)
    
    # Adjust column widths
    for i, width in enumerate([15, 15, 15, 15, 15]):
        daily_sheet.set_column(i, i, width)
    
    workbook.close()
    output.seek(0)
    return output