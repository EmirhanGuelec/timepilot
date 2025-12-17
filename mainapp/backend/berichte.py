from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.db.models import Sum
from mainapp.models import User, Module, Arbeitsbericht
from mainapp.roles import is_user_permitted
from django.contrib import messages
from datetime import datetime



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
    is_admin = user.role and user.role.name == 'Administrator'
    context = {
        'user_name': f"{user.first_name} {user.last_name}",
        'is_admin': is_admin,
        'berichte': berichte,
    }

    # If admin, provide a list of users for export/import selection
    if is_admin:
        users_qs = User.objects.all().order_by('first_name', 'last_name')
        # simple list of tuples (id, email, display_name)
        context['all_users'] = [
            {'id': u.id, 'email': u.email, 'display': f"{u.first_name} {u.last_name} ({u.email})"}
            for u in users_qs
        ]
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

