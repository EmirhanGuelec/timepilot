from django.shortcuts import  redirect
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

import json
from mainapp.models import User, Role
from mainapp.roles import (
    request_role_change,
    approve_role_request,
    reject_role_request,
    get_role_requests,
    is_user_permitted,
)

from django.contrib import messages



@require_http_methods(["POST"])
def request_role_form(request):
    """Handle role requests submitted via standard HTML form (session-based user)."""
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, 'Bitte einloggen, um eine Rolle anzufragen.')
        return redirect('login')

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        messages.error(request, 'Benutzer nicht gefunden.')
        return redirect('login')

    requested_role_name = request.POST.get('requested_role')
    reason = request.POST.get('reason', '').strip()
    
    if not requested_role_name:
        messages.error(request, 'Keine Rolle ausgewählt.')
        return redirect('profilseite')
    
    if not reason:
        messages.error(request, 'Bitte geben Sie eine Begründung für die Rollenanfrage ein.')
        return redirect('profilseite')

    # Validate role upgrade path
    current_role = user.role.name if user.role else 'Einfacher Nutzer'
    
    # Einfacher Nutzer kann nur VIP beantragen
    if current_role == 'Einfacher Nutzer' and requested_role_name not in ['VIP Anwender']:
        messages.error(request, 'Einfache Nutzer können nur VIP Anwender beantragen.')
        return redirect('profilseite')
    
    # VIP Anwender kann nur Administrator beantragen
    if current_role == 'VIP Anwender' and requested_role_name not in ['Administrator']:
        messages.error(request, 'VIP Anwender können nur Administrator beantragen.')
        return redirect('profilseite')
    
    # Administrator kann keine Rolle beantragen
    if current_role == 'Administrator':
        messages.error(request, 'Sie sind bereits Administrator.')
        return redirect('profilseite')
    
    # Check if already has pending request
    if user.role_request_pending:
        messages.warning(request, f'Sie haben bereits eine ausstehende Anfrage für "{user.role_request_pending.name}".')
        return redirect('profilseite')
    
    # Set role request
    try:
        requested_role = Role.objects.get(name=requested_role_name)
        user.role_request_pending = requested_role
        user.role_request_reason = reason
        user.save()
        messages.success(request, f'Rollenanfrage für "{requested_role_name}" wurde gesendet.')
    except Role.DoesNotExist:
        messages.error(request, 'Ungültige Rolle.')
    
    return redirect('profilseite')


@require_http_methods(["GET"])
def api_role_requests(request):
    """
    API endpoint to get pending role change requests (admin only).
    """
    # Check if user is admin
    user_id = request.GET.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'message': 'user_id required'}, status=400)
    
    user_id = int(user_id)
    if not is_user_permitted(user_id, 'admin'):
        return JsonResponse({'success': False, 'message': 'Admin permission required'}, status=403)
    
    requests_data = get_role_requests()
    pending = [r for r in requests_data if r['status'] == 'pending']
    return JsonResponse({'success': True, 'requests': pending})


@require_http_methods(["POST"])
def api_approve_role(request):
    """
    API endpoint to approve a role change request (admin only).
    When called from profile page, it creates a request instead of approving.
    """
    try:
        data = json.loads(request.body)
        user_id = data.get('user_id')
        requested_role = data.get('requested_role')
        request_id = data.get('request_id')
        
        # If request_id is present, this is an admin approval
        if request_id:
            # Check admin permission
            if not user_id or not is_user_permitted(int(user_id), 'admin'):
                return JsonResponse({'success': False, 'message': 'Admin permission required'}, status=403)
            
            result = approve_role_request(int(request_id))
            return JsonResponse(result)
        
        # Otherwise, this is a user requesting a role change
        if not user_id or not requested_role:
            return JsonResponse({'success': False, 'message': 'user_id and requested_role required'}, status=400)
        
        result = request_role_change(int(user_id), requested_role)
        return JsonResponse(result)
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'message': 'Invalid JSON'}, status=400)


@require_http_methods(["POST"])
def api_reject_role(request):
    """
    API endpoint to reject a role change request (admin only).
    """
    try:
        data = json.loads(request.body)
        user_id = data.get('user_id')  # Admin user ID
        request_id = data.get('request_id')
        
        # Check admin permission
        if not user_id or not is_user_permitted(int(user_id), 'admin'):
            return JsonResponse({'success': False, 'message': 'Admin permission required'}, status=403)
        
        result = reject_role_request(int(request_id))
        return JsonResponse(result)
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'message': 'Invalid JSON'}, status=400)


def admin_approve_role_request(request, user_id):
    """Admin genehmigt Rollenanfrage."""
    admin_id = request.session.get('user_id')
    if not admin_id:
        messages.error(request, 'Bitte einloggen.')
        return redirect('login')
    
    try:
        admin_user = User.objects.get(id=admin_id)
        admin_role_name = admin_user.role.name if admin_user.role else None
        
        if not admin_user.role:
            messages.error(request, f'Keine Rolle zugewiesen. Bitte kontaktieren Sie einen Administrator.')
            return redirect('startseite')
            
        if admin_role_name != 'Administrator':
            messages.error(request, f'Nur Administratoren haben Zugriff. Ihre Rolle: {admin_role_name}')
            return redirect('startseite')
    except User.DoesNotExist:
        request.session.flush()
        messages.error(request, 'Benutzer nicht gefunden.')
        return redirect('login')
    
    try:
        user = User.objects.get(id=user_id)
        if not user.role_request_pending:
            messages.error(request, 'Keine ausstehende Rollenanfrage.')
            return redirect('verwaltungsseite')
        
        # Approve: Set user's role to the requested role
        user.role = user.role_request_pending
        user.role_request_pending = None
        user.role_request_reason = None
        user.save()
        
        messages.success(request, f'Rollenanfrage für {user.first_name} {user.last_name} genehmigt.')
    except User.DoesNotExist:
        messages.error(request, 'Benutzer nicht gefunden.')
    
    return redirect('verwaltungsseite')


def admin_reject_role_request(request, user_id):
    """Admin lehnt Rollenanfrage ab."""
    admin_id = request.session.get('user_id')
    if not admin_id:
        messages.error(request, 'Bitte einloggen.')
        return redirect('login')
    
    try:
        admin_user = User.objects.get(id=admin_id)
        admin_role_name = admin_user.role.name if admin_user.role else None
        
        if not admin_user.role:
            messages.error(request, f'Keine Rolle zugewiesen. Bitte kontaktieren Sie einen Administrator.')
            return redirect('startseite')
            
        if admin_role_name != 'Administrator':
            messages.error(request, f'Nur Administratoren haben Zugriff. Ihre Rolle: {admin_role_name}')
            return redirect('startseite')
    except User.DoesNotExist:
        request.session.flush()
        messages.error(request, 'Benutzer nicht gefunden.')
        return redirect('login')
    
    try:
        user = User.objects.get(id=user_id)
        if not user.role_request_pending:
            messages.error(request, 'Keine ausstehende Rollenanfrage.')
            return redirect('verwaltungsseite')
        
        user.role_request_pending = None
        user.role_request_reason = None
        user.save()
        
        messages.success(request, f'Rollenanfrage für {user.first_name} {user.last_name} abgelehnt.')
    except User.DoesNotExist:
        messages.error(request, 'Benutzer nicht gefunden.')
    
    return redirect('verwaltungsseite')

