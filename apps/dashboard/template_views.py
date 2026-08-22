import os
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth import get_user_model
User = get_user_model()
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        u_name = request.POST.get('username')
        p_word = request.POST.get('password')
        user = authenticate(request, username=u_name, password=p_word)
        
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, 'login.html')

def signup_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        u_name = request.POST.get('username')
        email = request.POST.get('email')
        p_word = request.POST.get('password')

        if User.objects.filter(username=u_name).exists():
            messages.error(request, "Username is already taken.")
            return redirect('signup')
        
        user = User.objects.create_user(username=u_name, email=email, password=p_word)
        user.first_name = full_name
        user.save()

        # Explicitly assign the default backend to prevent multiple-backend ValueError
        backend = 'django.contrib.auth.backends.ModelBackend'
        user.backend = backend

        login(request, user, backend=backend)
        return redirect('dashboard')

    return render(request, 'signup.html')

@login_required(login_url='login')
def dashboard_view(request):
    return render(request, 'dashboard.html')

def logout_user(request):
    logout(request)
    return redirect('login')

@login_required(login_url='login')
def upload_view(request):
    if request.method == 'POST':
        student_count = request.POST.get('total_students')
        hall_number = request.POST.get('hall_number')
        camera_number = request.POST.get('camera_number')
        camera_quality = request.POST.get('camera_quality')
        
        video_file = request.FILES.get('video_file')
        
        if student_count:
            request.session['total_students'] = student_count
        if hall_number:
            request.session['hall_number'] = hall_number
        if camera_number:
            request.session['camera_number'] = camera_number
        if camera_quality:
            request.session['camera_quality'] = camera_quality
            
        if video_file:
            upload_dir = os.path.join(settings.MEDIA_ROOT, 'uploads', 'clips')
            os.makedirs(upload_dir, exist_ok=True)
            file_path = os.path.join(upload_dir, video_file.name)
            with open(file_path, 'wb+') as destination:
                for chunk in video_file.chunks():
                    destination.write(chunk)
            request.session['uploaded_video_name'] = video_file.name
        
        return redirect('analytics') 
        
    return render(request, 'upload.html')

@login_required(login_url='login')
def analytics_view(request):
    is_connected = True 
    
    student_count = request.session.get('total_students', '24')
    hall_num = request.session.get('hall_number', '04')
    cam_num = request.session.get('camera_number', '02')
    cam_qual = request.session.get('camera_quality', '1080p')
    
    incidents_data = []  # Keeps the review button locked until data is ready
    
    context = {
        'db_connected': is_connected,
        'model_connected': True,
        'total_students': student_count,
        'hall_number': hall_num,
        'camera_number': cam_num,
        'camera_quality': cam_qual,
        'session_integrity': 100,
        'incidents': incidents_data,
    }
    
    return render(request, 'analytics.html', context)