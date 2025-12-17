from django.shortcuts import render, redirect
from mainapp.models import User, Module
from django.shortcuts import render, redirect
from mainapp.models import User, Module
from django.contrib import messages


def verwaltungsseite(request):
    """Admin-Verwaltungsseite: Alle User, Rollenanträge, Module verwalten."""
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, 'Bitte einloggen.')
        return redirect('login')
    
    try:
        admin_user = User.objects.get(id=user_id)
        if not admin_user.role or admin_user.role.name != 'Administrator':
            messages.error(request, 'Nur Administratoren haben Zugriff auf die Verwaltungsseite.')
            return redirect('startseite')
    except User.DoesNotExist:
        request.session.flush()
        return redirect('login')
    
    # Get all users
    all_users = User.objects.all().select_related('role', 'role_request_pending')
    
    # Get pending role requests
    pending_requests = User.objects.filter(role_request_pending__isnull=False).select_related('role', 'role_request_pending')
    
    # Get all modules
    modules = Module.objects.all()
    
    context = {
        'user_name': f"{admin_user.first_name} {admin_user.last_name}",
        'is_admin': True,
        'all_users': all_users,
        'pending_requests': pending_requests,
        'modules': modules,
    }
    return render(request, 'mainapp/verwaltungsseite.html', context)
