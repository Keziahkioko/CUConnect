from django.urls import path, reverse_lazy
from . import views
from django.contrib.auth import views as auth_views # Import Django's default auth views
app_name = 'myapp'
urlpatterns = [
    path('', views.index, name='index'),
    path('status/lookup/', views.member_lookup, name='lookup'),
    path('register/', views.register_member, name='register'),
    path('confirm/', views.confirmation_view, name='confirmation' ),

    # Login / Logout
    path('staff/login/', auth_views.LoginView.as_view(template_name='myapp/login.html', redirect_authenticated_user=True), name='staff_login'),
    path('staff/logout/', auth_views.LogoutView.as_view(next_page='myapp:staff_login'), name='staff_logout'),

    # Dashboards
    path('dashboard/', views.main_dashboard_redirect, name='main_dashboard'),
    path('staff/dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('leader/dashboard/', views.leader_dashboard, name='leader_dashboard'),

    # PASSWORD RESET: use the custom view to allow optional SMS sending
    path('staff/password_reset/', views.StaffPasswordResetView.as_view(
        template_name='myapp/registration/password_reset_form.html',
        email_template_name='myapp/registration/password_reset_email.html',
        subject_template_name='myapp/registration/password_reset_subject.txt',
        success_url=reverse_lazy('myapp:password_reset_done'),
    ), name='password_reset'),

    path('staff/password_reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='myapp/registration/password_reset_done.html'
    ), name='password_reset_done'),

    # Single, correctly-formed confirm URL (no stray spaces)
    path('staff/reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='myapp/registration/password_reset_confirm.html',
        success_url=reverse_lazy('myapp:password_reset_complete'),
    ), name='password_reset_confirm'),

    path('staff/reset/done/', auth_views.PasswordResetCompleteView.as_view(
        template_name='myapp/registration/password_reset_complete.html'
    ), name='password_reset_complete'),

    path('api/mpesa/callback/', views.mpesa_callback, name='mpesa_callback'),
    path('initiate-payment/', views.initiate_payment, name='initiate_payment'),

]