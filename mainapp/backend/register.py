from django.shortcuts import render, redirect, get_object_or_404
from mainapp.models import User, Role, Module, Arbeitsbericht

def register(request):
    if request.method == 'POST':
        first_name = request.POST.get('vorname', '').strip()
        last_name = request.POST.get('nachname', '').strip()
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')
        
        # Validate input
        if not all([first_name, last_name, email, password]):
            context = {'error': 'Alle Felder sind erforderlich.'}
            return render(request, 'mainapp/register.html', context)
        
        # Check if email already exists
        if User.objects.filter(email=email).exists():
            context = {'error': 'Diese E-Mail ist bereits registriert.'}
            return render(request, 'mainapp/register.html', context)
        
        # Get default role (Einfacher Nutzer)
        default_role = Role.objects.get(name='Einfacher Nutzer')
        
        # Create user
        user = User(
            first_name=first_name,
            last_name=last_name,
            email=email,
            role=default_role
        )
        user.set_password(password)
        user.save()
        
        # Auto-login after registration: flush any existing session data then set minimal keys
        request.session.flush()
        request.session['user_id'] = user.id
        request.session['user_email'] = user.email
        request.session['user_name'] = f"{user.first_name} {user.last_name}"
        
        return redirect('startseite')
    
    return render(request, 'mainapp/register.html')