from django.urls import path
from . import views

urlpatterns = [
    # 🏠 HOME
    path('', views.home, name='home'),

    # 📊 DASHBOARD (redirection intelligente)
    path('dashboard/', views.dashboard, name='dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('user-dashboard/', views.user_dashboard, name='user_dashboard'),

    # 🔐 AUTH
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # 📚 COURSES
    path('create-course/', views.create_course, name='create_course'),
    path('enroll/<int:course_id>/', views.enroll_course, name='enroll'),
    path('buy/<int:course_id>/', views.create_checkout_session, name='buy'),

    # 📖 LESSON
    path('lesson/<int:lesson_id>/', views.lesson_view, name='lesson'),
    
    # urls.py
    path('create-lesson/', views.create_lesson_view, name='create_lesson'),
    
    # 📈 USER FEATURES
    path('progression/', views.progression_view, name='progression'),
    path('certificats/', views.certificates_view, name='certificats'),
    path('dashboard/enrollments/', views.user_dashboard, name='enrollments'),    
    path('dashboard/comments/', views.comments_dashboard_view, name='comments_dashboard'),

    # ⚙️ SETTINGS
    path('settings/', views.settings_view, name='settings'),
    path('dashboard/settings/', views.settings_view, name='dashboard_settings'),
    # notifications

    path('dashboard/notifications/', views.notifications_view, name='notifications'),
    path('dashboard/notifications/read/<int:notification_id>/', views.mark_notification_read, name='mark_notification_read'),
    
    # 👤 PROFIL & PAGES
    path('profil/', views.profil_view, name='profil'),
    path('about/', views.about_view, name='about'),
    path('contact/', views.contact_view, name='contact'),

    # 💳 STRIPE
    path('success/', views.success, name='success'),
    path('cancel/', views.cancel, name='cancel'),

    path('courses/', views.courses_page, name='courses'),
    path('generate-quiz/<int:lesson_id>/', views.generate_quiz, name='generate_quiz'),

    path('checkout/<int:course_id>/', views.checkout, name='checkout'),
    path('moncash/<int:course_id>/', views.moncash, name='moncash'),
    path('edit-course/<int:course_id>/', views.edit_course, name='edit_course'),

    path('quiz/<int:lesson_id>/', views.quiz_view, name='quiz'),
    path('quiz/result/<int:lesson_id>/', views.quiz_result_view, name='quiz_result'),


]