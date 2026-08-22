from django import forms

class ExamUploadForm(forms.Form):
    exam_name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. CS101 Midterm Examination'})
    )
    video_source = forms.CharField(required=False)
    video_file = forms.FileField(required=False)
    drive_link = forms.URLField(
        required=False,
        widget=forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://drive.google.com/...'})
    )
    seating_source = forms.CharField(required=False)
    seating_sheet = forms.FileField(required=False)
    seating_photo = forms.FileField(required=False)
    total_students = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 60'})
    )