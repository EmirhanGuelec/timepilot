from django.shortcuts import  redirect
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from mainapp.models import User
@require_http_methods(["POST"])
def change_password(request):
    """Handle password change via POST."""
    user_id = request.session.get('user_id')
    
    # Redirect to login if not logged in
    if not user_id:
        messages.error(request, 'Bitte einloggen.')
        return redirect('login')
    
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        request.session.flush()
        messages.error(request, 'Benutzer nicht gefunden.')
        return redirect('login')
    
    new_password = request.POST.get('new_password', '').strip()
    confirm_password = request.POST.get('confirm_password', '').strip()
    
    # Validate input
    if not new_password or not confirm_password:
        messages.error(request, 'Beide Passwortfelder sind erforderlich.')
        return redirect('profilseite')
    
    # Check if new passwords match
    if new_password != confirm_password:
        messages.error(request, 'Passwörter stimmen nicht überein.')
        return redirect('profilseite')
    
    # Update password
    user.set_password(new_password)
    user.save()
    
    messages.success(request, 'Passwort erfolgreich geändert.')
    return redirect('profilseite')
