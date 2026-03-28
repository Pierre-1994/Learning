from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

import stripe
import json
import openai

# ===================== 🔧 MODELS & FORMS =====================
from .models import (
    Course, Enrollment, Lesson, Comment,
    Progress, Certificate, Notification, Quiz, UserQuizResult, QuizResult
)
from .forms import CourseForm

# ===================== 🔐 CONFIGURATION STRIPE =====================
stripe.api_key = settings.STRIPE_SECRET_KEY

# ===================== 🔐 ROLES =====================
def is_admin(user):
    """Vérifie si l'utilisateur est admin/staff"""
    return user.is_staff

def is_prof(user):
    """Vérifie si l'utilisateur est un professeur"""
    return hasattr(user, 'profile') and user.profile.role == 'prof'

def is_student(user):
    """Vérifie si l'utilisateur est un étudiant"""
    return hasattr(user, 'profile') and user.profile.role == 'student'

# ===================== 🏠 HOME =====================
@login_required
def home(request):
    """Page d'accueil avec cours et notifications"""
    courses = Course.objects.all()
    notif_count = Notification.objects.filter(user=request.user, is_read=False).count()
    return render(request, 'home.html', {'courses': courses, 'notif_count': notif_count})

# ===================== 📊 DASHBOARD =====================
@login_required
def dashboard(request):
    """Redirige vers dashboard admin ou utilisateur"""
    if request.user.is_staff:
        return redirect('admin_dashboard')
    return redirect('user_dashboard')

# ===================== 👨‍💼 ADMIN =====================
@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    """Dashboard Admin avec tous les cours et utilisateurs"""
    courses = Course.objects.all()
    users = Enrollment.objects.all()
    return render(request, 'admin_dashboard.html', {'courses': courses, 'users': users})

# ===================== 👨‍🎓 USER =====================
@login_required
def user_dashboard(request):
    """Dashboard utilisateur avec ses inscriptions"""
    enrollments = Enrollment.objects.filter(user=request.user)
    return render(request, 'user_dashboard.html', {'enrollments': enrollments})

# ===================== 📝 AUTH =====================
def register_view(request):
    """Inscription utilisateur"""
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        user = form.save()
        login(request, user)
        # Crée une notification de bienvenue
        Notification.objects.create(user=user, message="Bienvenue sur la plateforme 🎉")
        return redirect('dashboard')
    return render(request, 'register.html', {'form': form})

def login_view(request):
    """Connexion utilisateur"""
    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get('username'),
            password=request.POST.get('password')
        )
        if user:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, "Identifiants invalides")
    return render(request, 'login.html')

def logout_view(request):
    """Déconnexion utilisateur"""
    logout(request)
    return redirect('login')

# ===================== 📚 COURSES =====================
@login_required
def courses_page(request):
    """Affiche la liste des cours"""
    courses = Course.objects.all()
    user_enrolled_courses = []  # Ici, logique pour récupérer cours suivis
    score = None
    return render(request, "courses.html", {
        "courses": courses,
        "user_enrolled_courses": user_enrolled_courses,
        "score": score,
        "students_count": 100,
        "instructors_count": 10,
    })

@login_required
@user_passes_test(is_admin)
def create_course(request):
    """Création d'un cours par l'admin"""
    form = CourseForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Cours créé avec succès 🎉")
        return redirect('admin_dashboard')
    return render(request, 'create_course.html', {'form': form})

@login_required
def edit_course(request, course_id):
    """Édition d'un cours existant"""
    course = get_object_or_404(Course, id=course_id)
    if request.method == 'POST':
        form = CourseForm(request.POST, instance=course)
        if form.is_valid():
            form.save()
            return redirect('courses')
    else:
        form = CourseForm(instance=course)
    return render(request, 'edit_course.html', {'form': form, 'course': course})

# ===================== 💰 ENROLL =====================
@login_required
def enroll_course(request, course_id):
    """Inscription à un cours"""
    course = get_object_or_404(Course, id=course_id)
    Enrollment.objects.get_or_create(user=request.user, course=course)
    Notification.objects.create(user=request.user, message=f"Inscription au cours {course.title}")
    return redirect('user_dashboard')

def buy_with_moncash(request, course_id):
    """Simule un paiement MonCash"""
    course = Course.objects.get(id=course_id)
    Enrollment.objects.create(user=request.user, course=course)
    return redirect('courses')

# ===================== 📖 LESSON =====================
@login_required
def lesson_view(request, lesson_id):
    """Affiche une leçon et gère les commentaires"""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    is_enrolled = Enrollment.objects.filter(user=request.user, course=lesson.course).exists()
    if not is_enrolled:
        messages.error(request, "Vous devez acheter ce cours 💳")
        return redirect('courses_page')
    comments = Comment.objects.filter(lesson=lesson)
    if request.method == "POST":
        content = request.POST.get('content')
        if content:
            Comment.objects.create(user=request.user, lesson=lesson, content=content)
            update_progress(request.user, lesson.course)
    return render(request, 'lesson.html', {'lesson': lesson, 'comments': comments})

# ===================== 📊 PROGRESS =====================
def update_progress(user, course):
    """Met à jour la progression d'un utilisateur sur un cours"""
    total = Lesson.objects.filter(course=course).count()
    done = Comment.objects.filter(user=user, lesson__course=course).count()
    percent = int((done / total) * 100) if total > 0 else 0
    progress, _ = Progress.objects.get_or_create(user=user, course=course)
    progress.percent = percent
    progress.save()
    if percent == 100:
        Certificate.objects.get_or_create(user=user, course=course)

@login_required
def progression_view(request):
    """Affiche la progression de l'utilisateur"""
    progresses = Progress.objects.filter(user=request.user)
    return render(request, 'progression.html', {'progresses': progresses})

@login_required
def certificates_view(request):
    """Affiche les certificats de l'utilisateur"""
    certificates = Certificate.objects.filter(user=request.user)
    return render(request, 'certificats.html', {'certificates': certificates})

# ===================== 💬 COMMENTS =====================
@login_required
def comments_dashboard_view(request):
    """Dashboard des commentaires de l'utilisateur"""
    comments = Comment.objects.filter(user=request.user)
    return render(request, 'comments_dashboard.html', {'comments': comments})

# ===================== ⚙️ USER =====================
@login_required
def settings_view(request):
    """Paramètres de l'utilisateur"""
    if request.method == "POST":
        request.user.username = request.POST.get('username')
        request.user.email = request.POST.get('email')
        request.user.save()
        messages.success(request, "Profil mis à jour")
    return render(request, 'settings.html')

@login_required
def profil_view(request):
    """Profil utilisateur"""
    return render(request, 'profil.html')

# ===================== 🌐 STATIC =====================
def about_view(request):
    """Page à propos"""
    return render(request, 'about.html')

def contact_view(request):
    """Page contact"""
    if request.method == "POST":
        messages.success(request, "Message envoyé !")
    return render(request, 'contact.html')

# ===================== 💳 STRIPE =====================
@login_required
def create_checkout_session(request, course_id):
    """Créer une session Stripe"""
    course = Course.objects.get(id=course_id)
    session = stripe.checkout.Session.create(
        payment_method_types=['card'],
        line_items=[{
            'price_data': {
                'currency': 'usd',
                'product_data': {'name': course.title},
                'unit_amount': int(course.price * 100),
            },
            'quantity': 1,
        }],
        mode='payment',
        success_url='http://localhost:8000/success/',
        cancel_url='http://localhost:8000/cancel/',
    )
    return redirect(session.url)

@login_required
def success(request):
    """Page succès après paiement"""
    course_id = request.GET.get('course_id')
    if course_id:
        course = Course.objects.get(id=course_id)
        Enrollment.objects.get_or_create(user=request.user, course=course)
    return render(request, 'success.html')

def cancel(request):
    """Page annulation paiement"""
    return render(request, 'cancel.html')

@csrf_exempt
def stripe_webhook(request):
    """Webhook Stripe"""
    payload = request.body
    event = stripe.Event.construct_from(json.loads(payload), stripe.api_key)
    if event.type == 'checkout.session.completed':
        print("Paiement réussi")
    return HttpResponse(status=200)

# ===================== 🔔 NOTIFICATIONS =====================
@login_required
def notifications_view(request):
    """Afficher les notifications"""
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'notifications.html', {'notifications': notifications})

@login_required
def mark_notification_read(request, notification_id):
    """Marquer notification comme lue"""
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.save()
    return JsonResponse({'status': 'ok'})

# ===================== 🎓 LESSON ADMIN =====================
@login_required
@user_passes_test(is_admin)
def create_lesson_view(request):
    """Création de leçon par admin"""
    if request.method == "POST":
        Lesson.objects.create(
            course_id=request.POST.get('course'),
            title=request.POST.get('title'),
            video_url=request.POST.get('video_url'),
            content=request.POST.get('content'),
        )
        messages.success(request, "Leçon ajoutée 🎉")
        return redirect('admin_dashboard')
    courses = Course.objects.all()
    return render(request, 'create_lesson.html', {'courses': courses})

# ===================== 🧠 QUIZ =====================
@login_required
@user_passes_test(is_admin)
def create_quiz_view(request, lesson_id):
    """Création d'un quiz par admin"""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    if request.method == "POST":
        Quiz.objects.create(
            lesson=lesson,
            question=request.POST.get('question'),
            option1=request.POST.get('option1'),
            option2=request.POST.get('option2'),
            option3=request.POST.get('option3'),
            option4=request.POST.get('option4'),
            correct_answer=request.POST.get('correct_answer'),
        )
        messages.success(request, "Quiz ajouté 🎯")
        return redirect('admin_dashboard')
    return render(request, 'create_quiz.html', {'lesson': lesson})

# ===================== 🤖 OPENAI QUIZ =====================
openai.api_key = settings.OPENAI_API_KEY

def generate_quiz_from_text(content):
    """Génération quiz avec OpenAI GPT"""
    prompt = f"""
    Génère 5 questions de quiz avec 4 options chacune.
    Donne aussi la bonne réponse.

    Format:
    Question:
    A)
    B)
    C)
    D)
    Réponse:

    Texte:
    {content}
    """
    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7
    )
    return response['choices'][0]['message']['content']

def generate_quiz(request, lesson_id):
    """Génération quiz pour une leçon via OpenAI"""
    lesson = Lesson.objects.get(id=lesson_id)
    ai_response = generate_quiz_from_text(lesson.content)
    # Parsing simple (à améliorer)
    blocks = ai_response.split("Question:")
    for block in blocks[1:]:
        lines = block.strip().split("\n")
        question = lines[0]
        options = [l.replace("A)", "").replace("B)", "").replace("C)", "").replace("D)", "").strip() for l in lines[1:5]]
        answer = lines[5].replace("Réponse:", "").strip()
        Quiz.objects.create(
            lesson=lesson,
            question=question,
            option1=options[0],
            option2=options[1],
            option3=options[2],
            option4=options[3],
            correct_answer=answer
        )
    return redirect('courses')

# ===================== 📝 QUIZ UTILISATEUR =====================
@login_required
def quiz_view(request, lesson_id):
    """Affiche le quiz et calcule le score utilisateur"""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    quiz_questions = lesson.quiz_set.all()
    if request.method == 'POST':
        score = 0
        total = quiz_questions.count()
        for q in quiz_questions:
            user_answer = request.POST.get(f'q{q.id}')
            if user_answer and int(user_answer) == q.correct_option_number:
                score += 1
        percentage = round((score / total) * 100)
        UserQuizResult.objects.create(user=request.user, lesson=lesson, score=percentage)
        messages.success(request, f"Votre score: {percentage}% ✅")
        return redirect('quiz_result', lesson_id=lesson.id)
    return render(request, 'quiz.html', {'lesson': lesson, 'quiz_questions': quiz_questions})

@login_required
def quiz_result_view(request, lesson_id):
    """Affiche les résultats d'un quiz pour une leçon"""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    results = QuizResult.objects.filter(lesson=lesson)
    return render(request, 'result.html', {'lesson': lesson, 'results': results})

# ===================== ⚡ AUTRES PAGES =====================
def checkout(request, course_id):
    """Page checkout (Stripe ou autre)"""
    course = get_object_or_404(Course, id=course_id)
    return render(request, 'checkout.html', {'course': course})

def moncash(request, course_id):
    """Page paiement MonCash"""
    course = get_object_or_404(Course, id=course_id)
    return render(request, 'moncash.html', {'course': course})