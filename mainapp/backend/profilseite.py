from django.shortcuts import render, redirect, get_object_or_404
from mainapp.models import User, Role, Module, Arbeitsbericht
from mainapp.roles import request_role_change
import json
from django.http import JsonResponse
from django.middleware.csrf import get_token

def profilseite(request):
    """
    Profile page. Also handles role change requests via POST.
    """
    user_id = request.session.get('user_id')
    
    # Redirect to login if not logged in
    if not user_id:
        return redirect('login')
    
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        request.session.flush()
        return redirect('login')
    
    if request.method == 'POST':
        # Expect: { "user_id": X, "requested_role": "vip" or "admin" }
        try:
            data = json.loads(request.body)
            user_id = data.get('user_id')
            requested_role = data.get('requested_role')
            
            result = request_role_change(user_id, requested_role)
            return JsonResponse(result)
        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'message': 'Invalid JSON'}, status=400)
    
    # GET: Return profile page with user info
    context = {
        'user_id': user_id,
        'user_name': f"{user.first_name} {user.last_name}",
        'first_name': user.first_name,
        'last_name': user.last_name,
        'email': user.email,
        'role': user.role.name if user.role else 'Einfacher Nutzer',
        'role_request_pending': user.role_request_pending.name if user.role_request_pending else None,
        'is_admin': user.role and user.role.name == 'Administrator'
    }

    # provide CSRF token for ajax POSTs
    context['csrf_token'] = get_token(request)
    response = render(request, 'mainapp/profilseite.html', context)
    # Ensure the CSRF cookie is set so client-side fetch can read it
    response.set_cookie('csrftoken', context['csrf_token'])
    return response