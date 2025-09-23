from django.core.management.base import BaseCommand
from FacultyView.utils import check_and_notify_low_attendance

class Command(BaseCommand):
    help = 'Send email notifications to students with low attendance'

    def add_arguments(self, parser):
        parser.add_argument(
            '--min-percentage',
            type=float,
            default=65.0,
            help='Minimum attendance percentage threshold'
        )

    def handle(self, *args, **options):
        min_percentage = options['min_percentage']
        notifications_sent = check_and_notify_low_attendance(min_percentage)
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully sent {notifications_sent} low attendance notifications'
            )
        )