from django.urls import path
from .views import login_view, change_password, PasswordResetRequestAPIView, PasswordResetConfirmAPIView

urlpatterns = [
    path("login/", login_view, name="login"),

    path("change-password/", change_password, name="change-password"),
    path("password-reset/request/", PasswordResetRequestAPIView.as_view(), name="password-reset-request"),
    path("password-reset/confirm/", PasswordResetConfirmAPIView.as_view(), name="password-reset-confirm"),

]

