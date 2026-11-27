from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.http import HttpResponse


@login_required
def dashboard(request):
    """Route user to role-specific dashboard template."""
    role = request.user.role
    templates = {
        'admin': 'dashboards/admin.html',
        'teacher': 'dashboards/teacher.html',
        'student': 'dashboards/student.html',
    }
    template = templates.get(role)
    if not template:
        return HttpResponse('Invalid role on user account', status=403)
    return render(request, template)


def home_view(request):
    """Public home page: institute info, stats, departments, public result search box."""
    from apps.accounts.models import StudentProfile, TeacherProfile
    from apps.academics.models import Department, Subject
    context = {
        'student_count': StudentProfile.objects.filter(is_active=True).count(),
        'teacher_count': TeacherProfile.objects.count(),
        'department_count': Department.objects.count(),
        'subject_count': Subject.objects.count(),
        'departments': Department.objects.all().order_by('code'),
    }
    return render(request, 'core/home.html', context)
