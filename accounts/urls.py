from django.urls import path

from . import password_reset, views

urlpatterns = [
    path("password/forgot/", password_reset.ForgotPasswordView.as_view(), name="password-forgot"),
    path("password/reset/", password_reset.ResetPasswordView.as_view(), name="password-reset"),
    path("register/", views.RegisterView.as_view(), name="register"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("me/", views.MeView.as_view(), name="me"),
    path("email/confirm/", views.ConfirmEmailView.as_view(), name="email-confirm"),
    path("email/resend/", views.ResendConfirmationView.as_view(), name="email-resend"),
    path("verification/", views.VerificationView.as_view(), name="verification"),
    path("verification/pending/", views.StaffVerificationListView.as_view(), name="verification-staff-list"),
    path("verification/<uuid:pk>/review/", views.StaffVerificationReviewView.as_view(), name="verification-review"),
    path(
        "verification/<uuid:pk>/document/",
        views.verification_document,
        name="verification-document",
    ),
]
