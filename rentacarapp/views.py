from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import date, datetime, timedelta
from django.db.models import Count, Sum, Q
from django.core.paginator import Paginator
from .forms import *
from .models import *

def is_admin(user):
    return user.is_staff or user.is_superuser

def auth_view(request):
    return render(request, 'auth.html')

def login_user(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Hoş geldiniz, {request.user.first_name} {request.user.last_name}!')
            return redirect('home')
        else:
            messages.error(request, 'Kullanıcı adı veya şifre hatalı!')
    
    return redirect('/auth#login')

def register_user(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        username = (request.POST.get('username') or '').strip()
        first_name = (request.POST.get('first_name') or '').strip()
        last_name = (request.POST.get('last_name') or '').strip()
        email = (request.POST.get('email') or '').strip()
        password1 = request.POST.get('password1') or ''
        password2 = request.POST.get('password2') or ''

        if not username:
            messages.error(request, 'Kullanıcı adı zorunludur!')
            return redirect('register')

        if password1 != password2:
            messages.error(request, 'Şifreler uyuşmuyor!')
            return redirect('register')

        if len(password1) < 6:
            messages.error(request, 'Şifre en az 6 karakter olmalıdır!')
            return redirect('register')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Bu kullanıcı adı zaten kullanılıyor! Başka bir kullanıcı adı deneyin.')
            return redirect('register')

        user = User.objects.create_user(
            username=username,
            password=password1,
            first_name=first_name,
            last_name=last_name,
            email=email,
        )
        login(request, user)
        messages.success(request, f'Kayıt başarılı. Hoş geldin {user.first_name} {user.last_name}!')
        return redirect('home')

    return redirect('/auth#register')

def logout_user(request):
    logout(request)
    messages.success(request, 'Başarıyla çıkış yaptınız.')
    return redirect('home')

def home_view(request):
    cars = Car.objects.filter(is_available=True)
    available_cars = cars
    
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    default_start = timezone.now().date()
    default_end = default_start + timedelta(days=1)
    
    try:

        if start_date and end_date:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
        else:
            start_date_obj = default_start
            end_date_obj = default_end
        
        today = timezone.now().date()
        if start_date_obj < today:
            start_date_obj = today
        if end_date_obj < start_date_obj:
            end_date_obj = start_date_obj + timedelta(days=1)
        
        reserved_cars = Reservation.objects.filter(
            Q(start_date__lte=end_date_obj) & Q(end_date__gte=start_date_obj)
        ).values_list('car_id', flat=True)
        
        available_cars = cars.exclude(id__in=reserved_cars)
        
    except ValueError:
        available_cars = cars
    
    context = {
        'cars': available_cars,
        'default_start': default_start.strftime('%Y-%m-%d'),
        'default_end': default_end.strftime('%Y-%m-%d'),
        'selected_start': start_date or default_start.strftime('%Y-%m-%d'),
        'selected_end': end_date or default_end.strftime('%Y-%m-%d'),
    }
    
    return render(request, 'home.html', context)

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    total_cars = Car.objects.count()
    available_cars = Car.objects.filter(is_available=True).count()
    total_users = User.objects.count()
    total_reservations = Reservation.objects.count()
    
    today = timezone.now().date()
    active_reservations = Reservation.objects.filter(
        end_date__gte=today
    ).count()
    
    month_ago = today - timedelta(days=30)
    monthly_revenue_qs = Reservation.objects.filter(
        start_date__gte=month_ago
    )
    
    monthly_revenue = 0
    for reservation in monthly_revenue_qs:
        days = (reservation.end_date - reservation.start_date).days
        monthly_revenue += float(reservation.car.rent_per_day) * days
    
    popular_cars = Car.objects.annotate(
        reservation_count=Count('reservation')
    ).order_by('-reservation_count')[:5]
    
    recent_reservations = Reservation.objects.select_related('car', 'user').order_by('-id')[:5]
    
    chart_labels = []
    chart_data = []
    
    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        chart_labels.append(date.strftime('%d %b'))
        count = Reservation.objects.filter(
            start_date=date
        ).count()
        chart_data.append(count)
    
    context = {
        'total_cars': total_cars,
        'available_cars': available_cars,
        'total_users': total_users,
        'total_reservations': total_reservations,
        'active_reservations': active_reservations,
        'monthly_revenue': monthly_revenue,
        'popular_cars': popular_cars,
        'recent_reservations': recent_reservations,
        'chart_labels': chart_labels,
        'chart_data': chart_data,
    }
    
    return render(request, 'siteadmin/dashboard.html', context)

@login_required
@user_passes_test(is_admin)
def admin_cars(request):
    cars = Car.objects.all().order_by('-id')
    
    search_query = request.GET.get('search', '')
    if search_query:
        cars = cars.filter(
            Q(brand__icontains=search_query) |
            Q(model__icontains=search_query) |
            Q(plate_number__icontains=search_query)
        )
    
    paginator = Paginator(cars, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'cars': page_obj,
        'search_query': search_query,
    }
    
    return render(request, 'siteadmin/cars.html', context)

@login_required
@user_passes_test(is_admin)
def admin_car_edit(request, car_id=None):
    if car_id:
        car = get_object_or_404(Car, id=car_id)
    else:
        car = None
    
    if request.method == 'POST':
        form = CarForm(request.POST, request.FILES, instance=car)
        if form.is_valid():
            form.save()
            messages.success(request, 'Araç başarıyla kaydedildi!')
            return redirect('siteadmin_cars')
    else:
        form = CarForm(instance=car)
    
    context = {
        'form': form,
        'car': car,
    }
    
    return render(request, 'siteadmin/car_edit.html', context)

@login_required
@user_passes_test(is_admin)
def admin_car_delete(request, car_id):
    car = get_object_or_404(Car, id=car_id)
    
    if request.method == 'POST':
        car.delete()
        messages.success(request, 'Araç başarıyla silindi!')
        return redirect('siteadmin_cars')
    
    return render(request, 'siteadmin/car_delete.html', {'car': car})

@login_required
@user_passes_test(is_admin)
def admin_users(request):
    users = User.objects.all().order_by('-date_joined')
    
    search_query = request.GET.get('search', '')
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    
    paginator = Paginator(users, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'users': page_obj,
        'search_query': search_query,
    }
    
    return render(request, 'siteadmin/users.html', context)

@login_required
@user_passes_test(is_admin)
def admin_user_edit(request, user_id):
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        user.username = request.POST.get('username')
        user.email = request.POST.get('email')
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        user.is_active = request.POST.get('is_active') == 'on'
        user.is_staff = request.POST.get('is_staff') == 'on'
        user.save()
        
        messages.success(request, 'Kullanıcı başarıyla güncellendi!')
        return redirect('siteadmin_users')
    
    context = {
        'user': user,
    }
    
    return render(request, 'siteadmin/user_edit.html', context)

@login_required
@user_passes_test(is_admin)
def admin_reservations(request):
    reservations = Reservation.objects.select_related('car', 'user').all().order_by('-id')
    
    status_filter = request.GET.get('status', 'all')
    if status_filter == 'active':
        today = timezone.now().date()
        reservations = reservations.filter(end_date__gte=today)
    elif status_filter == 'past':
        today = timezone.now().date()
        reservations = reservations.filter(end_date__lt=today)
    
    search_query = request.GET.get('search', '')
    if search_query:
        reservations = reservations.filter(
            Q(car__brand__icontains=search_query) |
            Q(car__model__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__email__icontains=search_query)
        )
    
    paginator = Paginator(reservations, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'reservations': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
    }
    
    return render(request, 'siteadmin/reservations.html', context)

@login_required
@user_passes_test(is_admin)
def admin_reservation_detail(request, reservation_id):
    reservation = get_object_or_404(
        Reservation.objects.select_related('car', 'user'),
        id=reservation_id
    )
    
    today = date.today()
    days_left = 0
    
    if reservation.is_past:
        days_left = (today - reservation.end_date).days
        days_left_abs = abs(days_left)
        days_left_text = f"{days_left_abs} gün önce bitti"
    elif reservation.is_ongoing:
        days_left = (reservation.end_date - today).days
        days_left_abs = days_left
        if days_left > 0:
            days_left_text = f"{days_left} gün kaldı"
        else:
            days_left_text = "Bugün bitiyor"
    else:
        days_left = (reservation.end_date - reservation.start_date).days
        days_left_abs = days_left
        days_left_text = f"{days_left} gün"
    
    context = {
        'reservation': reservation,
        'days_left': days_left,
        'days_left_abs': abs(days_left),
        'days_left_text': days_left_text,
        'today': today,
    }
    
    return render(request, 'siteadmin/reservation_detail.html', context)

@login_required
@user_passes_test(is_admin)
def admin_reservation_delete(request, reservation_id):
    reservation = get_object_or_404(
        Reservation.objects.select_related('car', 'user'),
        id=reservation_id
    )
    
    if request.method == 'POST':
        reservation.delete()
        
        messages.success(request, f"Rezervasyon başarıyla silindi. (ID: {reservation_id})")
        return redirect('siteadmin_reservations')
    
    context = {
        'reservation': reservation,
    }
    
    return render(request, 'siteadmin/reservation_delete.html', context)

@login_required
def user_reservations(request):
    reservations = Reservation.objects.filter(
        user=request.user
    ).select_related('car').order_by('-start_date')
    
    status_filter = request.GET.get('status', 'all')
    if status_filter == 'active':
        reservations = reservations.filter(end_date__gte=timezone.now().date())
    elif status_filter == 'past':
        reservations = reservations.filter(end_date__lt=timezone.now().date())
    elif status_filter == 'ongoing':
        today = timezone.now().date()
        reservations = reservations.filter(
            start_date__lte=today,
            end_date__gte=today
        )
    
    context = {
        'reservations': reservations,
        'status_filter': status_filter,
    }
    
    return render(request, 'reservations/user_reservations.html', context)

@login_required
def reservation_detail(request, reservation_id):
    reservation = get_object_or_404(
        Reservation.objects.select_related('car'),
        id=reservation_id,
        user=request.user
    )
    
    can_edit = reservation.is_active and not reservation.is_ongoing
    
    context = {
        'reservation': reservation,
        'can_edit': can_edit,
    }
    
    return render(request, 'reservations/reservation_detail.html', context)

@login_required
def edit_reservation(request, reservation_id):
    reservation = get_object_or_404(
        Reservation.objects.select_related('car'),
        id=reservation_id,
        user=request.user
    )
    
    if not reservation.is_active:
        messages.error(request, "Geçmiş rezervasyonları düzenleyemezsiniz.")
        return redirect('user_reservations')
    
    if reservation.is_ongoing:
        messages.error(request, "Devam eden rezervasyonları düzenleyemezsiniz.")
        return redirect('user_reservations')
    
    if request.method == 'POST':
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        
        try:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            if start_date_obj < timezone.now().date():
                messages.error(request, "Geçmiş bir tarih seçemezsiniz.")
                return redirect('edit_reservation', reservation_id)
            
            conflicting_reservations = Reservation.objects.filter(
                user=request.user,
                start_date__lte=end_date_obj,
                end_date__gte=start_date_obj
            ).exclude(id=reservation_id)
            
            if conflicting_reservations.exists():
                messages.error(request, "Bu tarihlerde zaten bir rezervasyonunuz bulunmaktadır.")
                return redirect('edit_reservation', reservation_id)
            
            if not reservation.car.is_available_for_dates(
                start_date_obj, 
                end_date_obj, 
                reservation_id
            ):
                messages.error(request, "Araç seçtiğiniz tarihlerde müsait değil.")
                return redirect('edit_reservation', reservation_id)
            
            reservation.start_date = start_date_obj
            reservation.end_date = end_date_obj
            reservation.save()
            
            messages.success(request, "Rezervasyon başarıyla güncellendi!")
            return redirect('reservation_detail', reservation_id)
            
        except ValueError:
            messages.error(request, "Geçersiz tarih formatı.")
    
    context = {
        'reservation': reservation,
        'min_date': timezone.now().date().strftime('%Y-%m-%d'),
        'max_date': (timezone.now().date() + timedelta(days=365)).strftime('%Y-%m-%d'),
    }
    
    return render(request, 'reservations/edit_reservation.html', context)

@login_required
def delete_reservation(request, reservation_id):
    reservation = get_object_or_404(
        Reservation.objects.select_related('car'),
        id=reservation_id,
        user=request.user
    )
    
    if request.method == 'POST':
        if reservation.is_ongoing and not (request.user.is_staff or request.user.is_superuser):
            messages.error(request, "Devam eden rezervasyonları silemezsiniz.")
            return redirect('reservation_detail', reservation_id)
        
        reservation_info = f"{reservation.car.brand} {reservation.car.model} ({reservation.start_date} - {reservation.end_date})"
        
        reservation.delete()
        
        messages.success(request, f"Rezervasyon başarıyla silindi: {reservation_info}")
        return redirect('user_reservations')
    
    context = {
        'reservation': reservation,
    }
    
    return render(request, 'reservations/delete_reservation.html', context)

@login_required
def make_reservation(request, car_id):
    car = get_object_or_404(Car, id=car_id)
    
    today = timezone.now().date()
    
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    
    if not start_date_str:
        start_date_str = today.strftime('%Y-%m-%d')
    if not end_date_str:
        tomorrow = today + timedelta(days=1)
        end_date_str = tomorrow.strftime('%Y-%m-%d')
    
    try:
        start_date_obj = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        end_date_obj = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        
        if start_date_obj < today:
            start_date_obj = today
            start_date_str = today.strftime('%Y-%m-%d')
        
        if end_date_obj <= start_date_obj:
            end_date_obj = start_date_obj + timedelta(days=1)
            end_date_str = end_date_obj.strftime('%Y-%m-%d')
            
    except ValueError:
        start_date_str = today.strftime('%Y-%m-%d')
        end_date_str = (today + timedelta(days=1)).strftime('%Y-%m-%d')
    
    if request.method == 'POST':
        start_date_str = request.POST.get('start_date')
        end_date_str = request.POST.get('end_date')
        
        try:
            start_date_obj = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date_obj = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            
            if start_date_obj < today:
                messages.error(request, "Geçmiş bir tarih seçemezsiniz.")
                return redirect('make_reservation', car_id)
            
            if end_date_obj < start_date_obj:
                messages.error(request, "Bitiş tarihi başlangıç tarihinden önce olamaz.")
                return redirect('make_reservation', car_id)
            
            conflicting_reservations = Reservation.objects.filter(
                user=request.user,
                start_date__lte=end_date_obj,
                end_date__gte=start_date_obj
            )
            
            if conflicting_reservations.exists():
                messages.error(request, "Bu tarihlerde zaten bir rezervasyonunuz bulunmaktadır.")
                return redirect('make_reservation', car_id)
            
            if not car.is_available_for_dates(start_date_obj, end_date_obj):
                messages.error(request, "Araç seçtiğiniz tarihlerde müsait değil.")
                return redirect('make_reservation', car_id)
            
            reservation = Reservation.objects.create(
                car=car,
                user=request.user,
                start_date=start_date_obj,
                end_date=end_date_obj
            )
            
            days = (end_date_obj - start_date_obj).days
            total_price = days * car.rent_per_day
            
            messages.success(request, 
                f"Rezervasyon başarıyla oluşturuldu! "
                f"Toplam ücret: {total_price:.2f} TL")
            return redirect('user_reservations')
            
        except ValueError:
            messages.error(request, "Geçersiz tarih formatı.")
    
    context = {
        'car': car,
        'start_date': start_date_str,
        'end_date': end_date_str,
        'min_date': today.strftime('%Y-%m-%d'),
        'max_date': (today + timedelta(days=365)).strftime('%Y-%m-%d'),
    }
    
    return render(request, 'reservations/make_reservation.html', context)

@login_required
@user_passes_test(is_admin)
def admin_reservation_edit(request, reservation_id):
    reservation = get_object_or_404(
        Reservation.objects.select_related('car', 'user'),
        id=reservation_id
    )
    
    if request.method == 'POST':
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        
        try:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            if start_date_obj > end_date_obj:
                messages.error(request, "Başlangıç tarihi bitiş tarihinden sonra olamaz.")
                return redirect('siteadmin_reservation_edit', reservation_id)
            
            conflicting_reservations = Reservation.objects.filter(
                user=reservation.user,
                start_date__lte=end_date_obj,
                end_date__gte=start_date_obj
            ).exclude(id=reservation_id)
            
            if conflicting_reservations.exists():
                messages.error(request, "Bu kullanıcının bu tarihlerde başka rezervasyonu var.")
                return redirect('siteadmin_reservation_edit', reservation_id)
            
            if not reservation.car.is_available_for_dates(
                start_date_obj, 
                end_date_obj, 
                reservation_id
            ):
                messages.error(request, "Araç seçilen tarihlerde müsait değil.")
                return redirect('siteadmin_reservation_edit', reservation_id)
            
            reservation.start_date = start_date_obj
            reservation.end_date = end_date_obj
            reservation.save()
            
            messages.success(request, "Rezervasyon başarıyla güncellendi!")
            return redirect('siteadmin_reservation_detail', reservation_id)
            
        except ValueError:
            messages.error(request, "Geçersiz tarih formatı.")
    
    context = {
        'reservation': reservation,
        'min_date': timezone.now().date().strftime('%Y-%m-%d'),
        'max_date': (timezone.now().date() + timedelta(days=365)).strftime('%Y-%m-%d'),
    }
    
    return render(request, 'siteadmin/reservation_edit.html', context)