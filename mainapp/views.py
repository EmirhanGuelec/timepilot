from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.middleware.csrf import get_token
from django.db import transaction
from django.db.models import Sum
import json
from mainapp.models import User, Role, Module, Arbeitsbericht
from mainapp.roles import (
    request_role_change,
    approve_role_request,
    reject_role_request,
    get_role_requests,
    is_user_permitted,
    save_role_lists,
)

from django.contrib import messages
from datetime import datetime


def index(request):
    # keep compatibility: redirect root index to startseite
    return redirect('startseite')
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

def startseite(request):
    user_id = request.session.get('user_id')
    context = {}
    if user_id:
        try:
            user = User.objects.get(id=user_id)
            context['user_name'] = f"{user.first_name} {user.last_name}"
            context['is_admin'] = user.role and user.role.name == 'Administrator'
            context['is_vip'] = user.role and user.role.name == 'VIP Anwender'
            
            # Lade Arbeitsberichte für den Kalender
            berichte = Arbeitsbericht.objects.filter(user=user).select_related('modul')
            berichte_json = []
            for bericht in berichte:
                berichte_json.append({
                    'datum': bericht.datum.strftime('%Y-%m-%d'),
                    'modul': bericht.modul.name,
                    'minuten': bericht.minuten,
                    'bericht': bericht.bericht
                })
            context['berichte_json'] = json.dumps(berichte_json)
        except User.DoesNotExist:
            pass
    return render(request, 'mainapp/startseite.html', context)


def impressum(request):
    user_id = request.session.get('user_id')
    context = {}
    if user_id:
        try:
            user = User.objects.get(id=user_id)
            context['user_name'] = f"{user.first_name} {user.last_name}"
            context['is_admin'] = user.role and user.role.name == 'Administrator'
        except User.DoesNotExist:
            pass
    return render(request, 'mainapp/impressum.html', context)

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

def logout(request):
    # Clear session
    request.session.flush()
    return redirect('login')
    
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


def spielseite(request):
    return render(request, 'mainapp/spielseite.html')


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


def zeit_bericht(request):
    """Generates a per-user time summary per module and renders a printable A4 report.

    Admins may view other users' reports by providing a `user_id` GET parameter.
    Regular users only see their own data.
    """
    session_user_id = request.session.get('user_id')
    if not session_user_id:
        return redirect('login')

    # Determine which user's report to show
    target_user = None
    requested_user_id = request.GET.get('user_id')
    if requested_user_id:
        # Only allow admins to request arbitrary user reports
        try:
            if not is_user_permitted(int(session_user_id), 'admin'):
                return HttpResponse('Admin permission required', status=403)
        except Exception:
            return HttpResponse('Admin permission required', status=403)
        try:
            target_user = User.objects.get(id=int(requested_user_id))
        except User.DoesNotExist:
            return HttpResponse('User not found', status=404)
    else:
        try:
            target_user = User.objects.get(id=session_user_id)
        except User.DoesNotExist:
            request.session.flush()
            return redirect('login')

    # Aggregate minutes per module
    aggregates = (
        Arbeitsbericht.objects
        .filter(user=target_user)
        .values('modul__id', 'modul__name')
        .annotate(total_min=Sum('minuten'))
        .order_by('-total_min')
    )

    total_minutes = sum(item['total_min'] or 0 for item in aggregates)

    rows = []
    for item in aggregates:
        mins = item['total_min'] or 0
        hours = mins // 60
        minutes = mins % 60
        hours_str = f"{hours}h {minutes}m" if hours else f"{minutes}m"
        percent = (mins / total_minutes * 100) if total_minutes > 0 else 0
        rows.append({
            'module_id': item['modul__id'],
            'module_name': item['modul__name'],
            'minutes': mins,
            'hours_str': hours_str,
            'percent': round(percent, 1),
        })

    total_hours = total_minutes // 60
    total_remaining = total_minutes % 60
    total_str = f"{total_hours}h {total_remaining}m" if total_hours else f"{total_remaining}m"

    context = {
        'user_name': f"{target_user.first_name} {target_user.last_name}",
        'rows': rows,
        'total_minutes': total_minutes,
        'total_str': total_str,
        'generated_at': datetime.now(),
        'is_admin_view': requested_user_id is not None and (session_user_id != int(requested_user_id)),
    }

    return render(request, 'mainapp/zeit_bericht.html', context)


# ============================================
# Arbeitsberichte Views
# ============================================

def arbeitsberichte_liste(request):
    """Zeigt alle Arbeitsberichte des eingeloggten Users."""
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, 'Bitte einloggen.')
        return redirect('login')
    
    try:
        user = User.objects.get(id=user_id)
        if not user.is_active:
            messages.error(request, 'Ihr Account wurde gesperrt.')
            return redirect('login')
    except User.DoesNotExist:
        request.session.flush()
        messages.error(request, 'Benutzer nicht gefunden.')
        return redirect('login')
    
    berichte = Arbeitsbericht.objects.filter(user=user)
    context = {
        'user_name': f"{user.first_name} {user.last_name}",
        'is_admin': user.role and user.role.name == 'Administrator',
        'berichte': berichte,
    }
    return render(request, 'mainapp/arbeitsberichte_liste.html', context)


def arbeitsbericht_erstellen(request):
    """Erstellt einen neuen Arbeitsbericht."""
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, 'Bitte einloggen.')
        return redirect('login')
    
    try:
        user = User.objects.get(id=user_id)
        if not user.is_active:
            messages.error(request, 'Ihr Account wurde gesperrt.')
            return redirect('login')
    except User.DoesNotExist:
        request.session.flush()
        messages.error(request, 'Benutzer nicht gefunden.')
        return redirect('login')
    
    if request.method == 'POST':
        modul_id = request.POST.get('modul')
        datum = request.POST.get('datum')
        minuten = request.POST.get('minuten')
        bericht = request.POST.get('bericht', '').strip()
        
        # Validate
        if not all([modul_id, datum, minuten, bericht]):
            messages.error(request, 'Alle Felder sind erforderlich.')
            module = Module.objects.all()
            context = {'user_name': f"{user.first_name} {user.last_name}", 'module': module}
            return render(request, 'mainapp/arbeitsbericht_form.html', context)
        
        try:
            modul = Module.objects.get(id=modul_id)
            minuten_int = int(minuten)
            
            # Validiere Arbeitszeit (max 24 Stunden = 1440 Minuten pro Tag)
            if minuten_int < 0:
                messages.error(request, 'Die Arbeitszeit darf nicht negativ sein.')
                module = Module.objects.all()
                context = {'user_name': f"{user.first_name} {user.last_name}", 'module': module, 'is_admin': user.role and user.role.name == 'Administrator'}
                return render(request, 'mainapp/arbeitsbericht_form.html', context)
            
            if minuten_int > 1440:
                messages.error(request, 'Die Arbeitszeit ist zu lang. Maximal 24 Stunden (1440 Minuten) pro Tag möglich.')
                module = Module.objects.all()
                context = {'user_name': f"{user.first_name} {user.last_name}", 'module': module, 'is_admin': user.role and user.role.name == 'Administrator'}
                return render(request, 'mainapp/arbeitsbericht_form.html', context)
            
            arbeitsbericht = Arbeitsbericht(
                user=user,
                modul=modul,
                datum=datum,
                minuten=minuten_int,
                bericht=bericht
            )
            arbeitsbericht.save()
            messages.success(request, 'Arbeitsbericht erfolgreich erstellt.')
            return redirect('arbeitsberichte_liste')
        except (Module.DoesNotExist, ValueError) as e:
            messages.error(request, 'Fehler beim Erstellen des Berichts. Bitte prüfen Sie Ihre Eingaben.')
    
    module = Module.objects.all()
    context = {
        'user_name': f"{user.first_name} {user.last_name}",
        'is_admin': user.role and user.role.name == 'Administrator',
        'module': module,
    }
    return render(request, 'mainapp/arbeitsbericht_form.html', context)


def arbeitsbericht_bearbeiten(request, bericht_id):
    """Bearbeitet einen vorhandenen Arbeitsbericht."""
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, 'Bitte einloggen.')
        return redirect('login')
    
    try:
        user = User.objects.get(id=user_id)
        if not user.is_active:
            messages.error(request, 'Ihr Account wurde gesperrt.')
            return redirect('login')
    except User.DoesNotExist:
        request.session.flush()
        messages.error(request, 'Benutzer nicht gefunden.')
        return redirect('login')
    
    bericht = get_object_or_404(Arbeitsbericht, id=bericht_id, user=user)
    
    if request.method == 'POST':
        modul_id = request.POST.get('modul')
        datum = request.POST.get('datum')
        minuten = request.POST.get('minuten')
        bericht_text = request.POST.get('bericht', '').strip()
        
        if not all([modul_id, datum, minuten, bericht_text]):
            messages.error(request, 'Alle Felder sind erforderlich.')
        else:
            try:
                modul = Module.objects.get(id=modul_id)
                minuten_int = int(minuten)
                
                # Validiere Arbeitszeit (max 24 Stunden = 1440 Minuten pro Tag)
                if minuten_int < 0:
                    messages.error(request, 'Die Arbeitszeit darf nicht negativ sein.')
                    module = Module.objects.all()
                    context = {
                        'user_name': f"{user.first_name} {user.last_name}",
                        'is_admin': user.role and user.role.name == 'Administrator',
                        'module': module,
                        'bericht': bericht,
                    }
                    return render(request, 'mainapp/arbeitsbericht_form.html', context)
                
                if minuten_int > 1440:
                    messages.error(request, 'Die Arbeitszeit ist zu lang. Maximal 24 Stunden (1440 Minuten) pro Tag möglich.')
                    module = Module.objects.all()
                    context = {
                        'user_name': f"{user.first_name} {user.last_name}",
                        'is_admin': user.role and user.role.name == 'Administrator',
                        'module': module,
                        'bericht': bericht,
                    }
                    return render(request, 'mainapp/arbeitsbericht_form.html', context)
                
                bericht.modul = modul
                bericht.datum = datum
                bericht.minuten = minuten_int
                bericht.bericht = bericht_text
                bericht.save()
                messages.success(request, 'Arbeitsbericht erfolgreich aktualisiert.')
                return redirect('arbeitsberichte_liste')
            except (Module.DoesNotExist, ValueError):
                messages.error(request, 'Fehler beim Aktualisieren des Berichts. Bitte prüfen Sie Ihre Eingaben.')
    
    module = Module.objects.all()
    context = {
        'user_name': f"{user.first_name} {user.last_name}",
        'is_admin': user.role and user.role.name == 'Administrator',
        'module': module,
        'bericht': bericht,
    }
    return render(request, 'mainapp/arbeitsbericht_form.html', context)


def arbeitsbericht_loeschen(request, bericht_id):
    """Löscht einen Arbeitsbericht."""
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, 'Bitte einloggen.')
        return redirect('login')
    
    try:
        user = User.objects.get(id=user_id)
        if not user.is_active:
            messages.error(request, 'Ihr Account wurde gesperrt.')
            return redirect('login')
    except User.DoesNotExist:
        request.session.flush()
        messages.error(request, 'Benutzer nicht gefunden.')
        return redirect('login')
    
    bericht = get_object_or_404(Arbeitsbericht, id=bericht_id, user=user)
    bericht.delete()
    messages.success(request, 'Arbeitsbericht gelöscht.')
    return redirect('arbeitsberichte_liste')


# ============================================
# Admin Views
# ============================================

# ============================================
# Admin Views
# ============================================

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


def admin_toggle_user_active(request, user_id):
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


@require_http_methods(["POST"])
def admin_create_module(request):
    """Allow administrators to create a new Module."""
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

    name = request.POST.get('name', '').strip()
    description = request.POST.get('description', '').strip()
    if not name:
        messages.error(request, 'Der Modulname darf nicht leer sein.')
        return redirect('verwaltungsseite')

    # Prevent duplicates
    if Module.objects.filter(name__iexact=name).exists():
        messages.error(request, f'Modul "{name}" existiert bereits.')
        return redirect('verwaltungsseite')

    Module.objects.create(name=name, description=description)
    messages.success(request, f'Modul "{name}" wurde erstellt.')
    return redirect('verwaltungsseite')


@require_http_methods(["POST"])
def admin_delete_module(request, module_id):
    """Allow administrators to delete a Module. Will prevent deletion if reports exist."""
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
        modul = Module.objects.get(id=module_id)
    except Module.DoesNotExist:
        messages.error(request, 'Modul nicht gefunden.')
        return redirect('verwaltungsseite')

    # Prevent removal if there are arbeitsberichte referencing this module
    if modul.arbeitsberichte.exists():
        messages.error(request, f'Modul "{modul.name}" kann nicht gelöscht werden — es gibt Arbeitsberichte dazu.')
        return redirect('verwaltungsseite')

    modul.delete()
    messages.success(request, f'Modul "{modul.name}" wurde gelöscht.')
    return redirect('verwaltungsseite')


@require_http_methods(["GET"])
def export_user_data(request):
    """Export user data as JSON. Only for logged-in VIP users."""
    user_id = request.session.get('user_id')
    
    if not user_id:
        return redirect('login')
    
    try:
        user = User.objects.get(id=user_id)
        # Check if user is VIP
        if not user.role or user.role.name != 'VIP Anwender':
            return redirect('startseite')
    except User.DoesNotExist:
        request.session.flush()
        return redirect('login')
    
    # Collect user data
    user_data = {
        'user': {
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email,
            'role': user.role.name if user.role else None,
            'created_at': user.created_at.isoformat(),
            'updated_at': user.updated_at.isoformat(),
        },
        'arbeitsberichte': []
    }
    
    # Add all work reports
    arbeitsberichte = Arbeitsbericht.objects.filter(user=user)
    for bericht in arbeitsberichte:
        user_data['arbeitsberichte'].append({
            'id': bericht.id,
            'modul': bericht.modul.name,
            'datum': bericht.datum.isoformat(),
            'minuten': bericht.minuten,
            'bericht': bericht.bericht,
            'created_at': bericht.created_at.isoformat(),
            'updated_at': bericht.updated_at.isoformat(),
        })
    
    # Create JSON response
    response = HttpResponse(json.dumps(user_data, indent=2, ensure_ascii=False), content_type='application/json')
    response['Content-Disposition'] = f'attachment; filename="timepilot_data_{user.email}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json"'
    return response


@require_http_methods(["POST"])
def import_user_data(request):
    """Import user data from JSON file. Only for logged-in VIP users. Overwrites existing data."""
    user_id = request.session.get('user_id')
    
    if not user_id:
        return redirect('login')
    
    try:
        user = User.objects.get(id=user_id)
        # Check if user is VIP
        if not user.role or user.role.name != 'VIP Anwender':
            return redirect('startseite')
    except User.DoesNotExist:
        request.session.flush()
        return redirect('login')
    
    # Check if file was uploaded
    if 'data_file' not in request.FILES:
        messages.error(request, 'Keine Datei hochgeladen.')
        return redirect('startseite')
    
    file = request.FILES['data_file']
    
    try:
        # Read and parse JSON
        file_content = file.read().decode('utf-8')
        data = json.loads(file_content)
        
        # Validate structure
        if 'arbeitsberichte' not in data:
            messages.error(request, 'Ungültiges Dateiformat: "arbeitsberichte" nicht gefunden.')
            return redirect('startseite')
        
        # Delete existing work reports for this user
        Arbeitsbericht.objects.filter(user=user).delete()
        
        # Import work reports
        imported_count = 0
        for bericht_data in data.get('arbeitsberichte', []):
            try:
                # Find the module
                modul = Module.objects.get(name=bericht_data['modul'])
                
                # Create new work report
                Arbeitsbericht.objects.create(
                    user=user,
                    modul=modul,
                    datum=bericht_data['datum'],
                    minuten=int(bericht_data['minuten']),
                    bericht=bericht_data['bericht']
                )
                imported_count += 1
            except Module.DoesNotExist:
                messages.warning(request, f'Modul "{bericht_data["modul"]}" existiert nicht. Eintrag übersprungen.')
            except (KeyError, ValueError) as e:
                messages.warning(request, f'Fehler beim Import eines Eintrags: {str(e)}')
        
        messages.success(request, f'{imported_count} Arbeitsberichte erfolgreich importiert.')
    
    except json.JSONDecodeError:
        messages.error(request, 'Ungültiges JSON-Format.')
    except Exception as e:
        messages.error(request, f'Fehler beim Import: {str(e)}')
    
    return redirect('startseite')