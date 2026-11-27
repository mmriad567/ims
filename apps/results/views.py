from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.forms import modelformset_factory
from django import forms
from django.http import HttpResponse
from django.contrib import messages
from io import BytesIO
from reportlab.lib.units import mm

from apps.core.pdf_utils import get_base_pdf_story, get_styled_table, build_pdf
from apps.core.decorators import role_required
from apps.academics.models import Subject
from apps.accounts.models import StudentProfile
from .models import Exam, Mark
from .services import calculate_subject_gpa, calculate_overall_result


class MarkForm(forms.ModelForm):
    """Form for a single student's mark in one exam."""

    class Meta:
        """Limit the form to score and absence fields."""

        model = Mark
        fields = ['marks_obtained', 'is_absent']
        widgets = {
            'marks_obtained': forms.NumberInput(
                attrs={
                    'class': 'w-24 border rounded px-2 py-1',
                    'step': '0.01',
                }
            ),
        }


MarkFormSet = modelformset_factory(
    Mark, form=MarkForm, extra=0, can_delete=False,
)


@login_required
@role_required('teacher')
def exam_list(request):
    """Show exams for subjects assigned to the teacher."""
    exams = Exam.objects.filter(
        subject__teachers=request.user.teacher_profile
    ).select_related('subject', 'section').order_by('-date')
    return render(request, 'results/exam_list.html', {'exams': exams})


@login_required
@role_required('teacher')
def exam_marks_edit(request, exam_id):
    """Enter or edit marks for all active students in an exam's section."""
    exam = get_object_or_404(
        Exam, id=exam_id, subject__teachers=request.user.teacher_profile
    )
    students = StudentProfile.objects.filter(
        section=exam.section, is_active=True
    ).order_by('roll_no')

    for s in students:
        Mark.objects.get_or_create(
            exam=exam, student=s,
            defaults={'marks_obtained': 0, 'is_absent': False},
        )

    queryset = Mark.objects.filter(exam=exam).select_related(
        'student__user'
    ).order_by('student__roll_no')

    if request.method == 'POST':
        formset = MarkFormSet(request.POST, queryset=queryset)
        if formset.is_valid():
            formset.save()
            messages.success(request, "Marks updated successfully!")
            return redirect('results:exam_marks_edit', exam_id=exam.id)
    else:
        formset = MarkFormSet(queryset=queryset)

    paired = list(zip(formset.forms, queryset))
    return render(request, 'results/marks_edit.html', {
        'exam': exam, 'formset': formset, 'paired': paired,
    })


@login_required
@role_required('student')
def my_result(request):
    """Show overall GPA and subject-wise breakdown for the logged-in student."""
    student = request.user.student_profile
    result = calculate_overall_result(student)
    return render(request, 'results/my_result.html', {
        'student': student, 'result': result,
    })


@login_required
@role_required('student')
def my_result_detail(request, subject_id):
    """Show exam-wise marks and GPA for one subject."""
    student = request.user.student_profile
    subject = get_object_or_404(
        Subject, id=subject_id, semester=student.section.semester
    )
    subject_result = calculate_subject_gpa(student, subject)
    return render(request, 'results/my_result_detail.html', {
        'student': student, 'subject': subject, 'result': subject_result,
    })


@login_required
@role_required('student')
def my_result_pdf(request):
    """Generate and return a PDF transcript of the student's overall result."""
    student = request.user.student_profile
    result = calculate_overall_result(student)

    buffer = BytesIO()
    story = get_base_pdf_story(
        "Magura Polytechnic Institute",
        [
            "Overall Result Transcript",
            f"Student: {student.user.full_name} | Roll: {student.roll_no}",
            f"Overall GPA: {result['overall_gpa'] if result['overall_gpa'] is not None else 'Not Published'}"
        ]
    )

    table_data = [["Subject Code", "Subject Name", "GPA", "Status"]]
    for subj_res in result['subjects']:
        gpa = subj_res['gpa'] if subj_res['gpa'] is not None else '-'
        status = "Passed" if not subj_res['has_fail'] and subj_res['gpa'] is not None else ("Failed" if subj_res['has_fail'] else "Pending")
        table_data.append([subj_res['subject'].code, subj_res['subject'].name, str(gpa), status])

    story.append(get_styled_table(table_data, col_widths=[45*mm, 85*mm, 25*mm, 25*mm]))
    build_pdf(buffer, story, signature_labels=("Class Teacher", "Head of Department"))

    pdf = buffer.getvalue()
    buffer.close()
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="result_{student.roll_no}.pdf"'
    return response


def public_result_view(request):
    """Public result lookup by roll_no — no login required."""
    roll_no = request.GET.get('roll', '').strip()
    student = None
    results = []
    error = None
    overall = None
    if roll_no:
        try:
            student = StudentProfile.objects.select_related(
                'user', 'section__semester__department'
            ).get(roll_no=roll_no, is_active=True)
            overall = calculate_overall_result(student)
            results = overall['subjects']
        except StudentProfile.DoesNotExist:
            error = f'No student found with roll number "{roll_no}".'
    return render(request, 'results/public_result.html', {
        'roll_no': roll_no,
        'student': student,
        'results': results,
        'overall': overall,
        'error': error,
    })
