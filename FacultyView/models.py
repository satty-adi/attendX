from django.db import models
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator,
)
from django.utils import timezone
from datetime import datetime, timedelta


class Section(models.Model):
    section = models.CharField(max_length=2)

    def __str__(self) -> str:
        return self.section


class Year(models.Model):
    year = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(4)],
    )

    def __str__(self) -> str:
        return str(self.year)


class Branch(models.Model):
    branch = models.CharField(max_length=10)

    def __str__(self) -> str:
        return self.branch


class Course(models.Model):
    code = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=100)
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE)
    year = models.ForeignKey(Year, on_delete=models.CASCADE)

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class Student(models.Model):
    s_roll = models.CharField(max_length=20, primary_key=True)
    s_fname = models.CharField(max_length=20)
    s_lname = models.CharField(max_length=20)
    s_email = models.EmailField(max_length=254, blank=True)
    s_branch = models.ForeignKey(Branch, on_delete=models.CASCADE)
    s_section = models.ForeignKey(Section, on_delete=models.CASCADE)
    s_year = models.ForeignKey(Year, on_delete=models.CASCADE)

    def __str__(self) -> str:
        return f"{self.s_fname} {self.s_lname} - {self.s_roll} - {self.s_branch}({self.s_year}{self.s_section})"

    def get_attendance_percentage(self, course=None, start_date=None, end_date=None):
        """Calculate attendance percentage for a student"""
        if start_date is None:
            start_date = timezone.now() - timedelta(days=90)  # Last 90 days by default
        if end_date is None:
            end_date = timezone.now()

        # Get total classes
        classes_query = AttendanceSession.objects.filter(
            date__range=(start_date, end_date),
            branch=self.s_branch,
            year=self.s_year,
            section=self.s_section
        )
        if course:
            classes_query = classes_query.filter(course=course)
        
        total_classes = classes_query.count()
        if total_classes == 0:
            return 100  # No classes held

        # Get attended classes
        attended_classes = Attendance.objects.filter(
            student=self,
            session__date__range=(start_date, end_date),
            session__branch=self.s_branch,
            session__year=self.s_year,
            session__section=self.s_section,
            present=True
        )
        if course:
            attended_classes = attended_classes.filter(session__course=course)
        
        attended_count = attended_classes.count()
        
        return (attended_count / total_classes) * 100 if total_classes > 0 else 0


class AttendanceSession(models.Model):
    date = models.DateField(default=timezone.now)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE)
    section = models.ForeignKey(Section, on_delete=models.CASCADE)
    year = models.ForeignKey(Year, on_delete=models.CASCADE)
    faculty = models.CharField(max_length=100)  # Faculty who took the class
    
    class Meta:
        unique_together = ['date', 'course', 'branch', 'section', 'year']

    def __str__(self) -> str:
        return f"{self.course} - {self.date} - {self.branch}{self.year}{self.section}"


class Attendance(models.Model):
    session = models.ForeignKey(AttendanceSession, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    present = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['session', 'student']

    def __str__(self) -> str:
        return f"{self.student} - {self.session.date} - {'Present' if self.present else 'Absent'}"
