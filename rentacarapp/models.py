from django.db import models
from django.contrib.auth.models import User

class Car(models.Model):
    plate_number = models.CharField(max_length=10, unique=True, null=False, blank=False)
    brand = models.CharField(max_length=50, null=False, blank=False)
    model = models.CharField(max_length=50, null=False, blank=False)
    year = models.IntegerField(null=False, blank=False)
    gear = models.CharField(max_length=50, null=False, blank=False, choices=[('m', 'Manuel'), ('a', 'Otomatik')])
    rent_per_day = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.CharField(max_length=255, null=True, blank=True)
    is_available = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = "Arabalar"
        verbose_name_plural = "Arabalar"

    def __str__(self):
        return f"{self.brand} {self.model} ({self.year}) - {self.plate_number}"

    def is_available_for_dates(self, start_date, end_date, exclude_reservation_id=None):
        queryset = Reservation.objects.filter(
            car=self,
            start_date__lte=end_date,
            end_date__gte=start_date
        )
        
        if exclude_reservation_id:
            queryset = queryset.exclude(id=exclude_reservation_id)
        
        return not queryset.exists()
    
    def get_available_dates(self, days_ahead=90):
        from datetime import date, timedelta
        from django.utils import timezone
        
        today = timezone.now().date()
        dates = []
        
        for i in range(days_ahead):
            check_date = today + timedelta(days=i)
            
            is_available = not Reservation.objects.filter(
                car=self,
                start_date__lte=check_date,
                end_date__gte=check_date
            ).exists()
            
            dates.append({
                'date': check_date,
                'available': is_available,
                'is_weekend': check_date.weekday() >= 5
            })
        
        return dates

class Reservation(models.Model):
    car = models.ForeignKey(Car, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Rezervasyonlar"
        verbose_name_plural = "Rezervasyonlar"
    
    def __str__(self):
        return f"{self.user} - {self.car} ({self.start_date} - {self.end_date})"
    
    def clean(self):
        if self.start_date > self.end_date:
            raise ValidationError("Başlangıç tarihi bitiş tarihinden sonra olamaz.")
        
        conflicting_reservations = Reservation.objects.filter(
            user=self.user,
            start_date__lte=self.end_date,
            end_date__gte=self.start_date
        ).exclude(id=self.id)
        
        if conflicting_reservations.exists():
            raise ValidationError("Bu tarihlerde zaten bir rezervasyonunuz bulunmaktadır.")
        
        conflicting_car_reservations = Reservation.objects.filter(
            car=self.car,
            start_date__lte=self.end_date,
            end_date__gte=self.start_date
        ).exclude(id=self.id)
        
        if conflicting_car_reservations.exists():
            raise ValidationError("Bu araç seçtiğiniz tarihlerde müsait değil.")
        
        if not self.car.is_available:
            raise ValidationError("Bu araç şu anda kiralanabilir durumda değil.")
    
    @property
    def duration(self):
        return (self.end_date - self.start_date).days
    
    @property
    def total_price(self):
        return self.duration * self.car.rent_per_day
    
    @property
    def is_active(self):
        from django.utils import timezone
        today = timezone.now().date()
        return self.end_date >= today
    
    @property
    def is_past(self):
        from django.utils import timezone
        today = timezone.now().date()
        return self.end_date < today
    
    @property
    def is_ongoing(self):
        from django.utils import timezone
        today = timezone.now().date()
        return self.start_date <= today <= self.end_date

    @property
    def days_left(self):
        from django.utils import timezone
        today = timezone.now().date()
        
        if self.is_past:
            return (self.end_date - today).days
        elif self.is_ongoing:
            return (self.end_date - today).days
        else:
            return (self.end_date - self.start_date).days