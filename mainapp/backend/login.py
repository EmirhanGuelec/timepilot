from django.shortcuts import render, redirect, get_object_or_404
from mainapp.models import User, Role, Module, Arbeitsbericht


def login(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')
        
        if not email or not password:
            context = {'error': 'E-Mail und Passwort sind erforderlich.'}
            return render(request, 'mainapp/login.html', context)
        
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            context = {'error': 'Kein Benutzer mit dieser E-Mail gefunden.'}
            return render(request, 'mainapp/login.html', context)

        # Check if user is active
        if not user.is_active:
            context = {'error': 'Ihr Account wurde gesperrt. Bitte kontaktieren Sie einen Administrator.'}
            return render(request, 'mainapp/login.html', context)

        # Check password
        try:
            if not user.check_password(password):
                context = {'error': 'Falsches Passwort.'}
                return render(request, 'mainapp/login.html', context)
        except Exception:
            # In case password field is malformed
            context = {'error': 'Fehler beim Überprüfen des Passworts.'}
            return render(request, 'mainapp/login.html', context)

        # Login successful - flush any existing session data then create a clean session
        request.session.flush()
        request.session['user_id'] = user.id
        request.session['user_email'] = user.email
        request.session['user_name'] = f"{user.first_name} {user.last_name}"
        request.session['user_role'] = user.role.name if user.role else 'Einfacher Nutzer'
        return redirect('startseite')
    
    return render(request, 'mainapp/login.html')