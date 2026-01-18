from django.urls import path
from . import views


urlpatterns = [

    # Anasayfa
    path('', views.home_view, name='home'),

    # Site Admin Paneli
    path('siteadmin/dashboard', views.admin_dashboard, name='siteadmin_dashboard'),
    path('siteadmin/cars', views.admin_cars, name='siteadmin_cars'),
    path('siteadmin/cars/add', views.admin_car_edit, name='siteadmin_car_add'),
    path('siteadmin/cars/edit/<int:car_id>', views.admin_car_edit, name='siteadmin_car_edit'),
    path('siteadmin/cars/delete/<int:car_id>', views.admin_car_delete, name='siteadmin_car_delete'),
    path('siteadmin/users', views.admin_users, name='siteadmin_users'),
    path('siteadmin/users/edit/<int:user_id>', views.admin_user_edit, name='siteadmin_user_edit'),
    path('siteadmin/reservations', views.admin_reservations, name='siteadmin_reservations'),
    path('siteadmin/reservations/<int:reservation_id>', views.admin_reservation_detail, name='siteadmin_reservation_detail'),
    path('siteadmin/reservations/edit/<int:reservation_id>', views.admin_reservation_edit, name='siteadmin_reservation_edit'),
    path('siteadmin/reservations/delete/<int:reservation_id>', views.admin_reservation_delete, name='siteadmin_reservation_delete'),

    # Kullanıcı rezervasyon
    path('reservations', views.user_reservations, name='user_reservations'),
    path('reservation/<int:reservation_id>', views.reservation_detail, name='reservation_detail'),
    path('reservation/<int:reservation_id>/edit', views.edit_reservation, name='edit_reservation'),
    path('reservation/<int:reservation_id>/delete', views.delete_reservation, name='delete_reservation'),
    path('reservation-make/<int:car_id>', views.make_reservation, name='make_reservation'),
    

    # Giriş çıkış kayıt
    path('auth', views.auth_view, name='auth'),
    path('login/', views.login_user, name='login'),
    path('register/', views.register_user, name='register'),
    path('logout/', views.logout_user, name='logout'),
]