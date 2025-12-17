
from django.shortcuts import  redirect
from mainapp.models import User
from django.contrib import messages


def admin_toggle_user(request, user_id):
    """Admin sperrt/entsperrt einen Benutzer."""
    admin_id = request.session.get('user_id')
    if not admin_id:
        messages.error(request, 'Bitte einloggen.')
        return redirect('login')
    
    try:
        admin_user = User.objects.get(id=admin_id)
        if not admin_user.role or admin_user.role.name != 'Administrator':
            messages.error(request, 'Nur Administratoren haben Zugriff.')
            return redirect('startseite')
    except User.DoesNotExist:
        request.session.flush()
        return redirect('login')
    
    try:
        user = User.objects.get(id=user_id)
        user.is_active = not user.is_active
        user.save()
        
        status = 'entsperrt' if user.is_active else 'gesperrt'
        messages.success(request, f'Benutzer {user.first_name} {user.last_name} wurde {status}.')
    except User.DoesNotExist:
        messages.error(request, 'Benutzer nicht gefunden.')
    
    return redirect('verwaltungsseite')
