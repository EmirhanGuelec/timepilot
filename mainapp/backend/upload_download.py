
from django.shortcuts import  redirect
from django.http import  HttpResponse
from django.views.decorators.http import require_http_methods
import json
from mainapp.models import User, Module, Arbeitsbericht
from django.contrib import messages
from datetime import datetime

@require_http_methods(["GET"])
def export_user_data(request):
    """Export user data as JSON.

    - Regular VIP users may export their own data.
    - Administrators may export any user's data by supplying `email` GET parameter.
    """
    session_user_id = request.session.get('user_id')
    if not session_user_id:
        return redirect('login')

    # Determine if admin requested another user's export
    target_email = request.GET.get('email')

    try:
        session_user = User.objects.get(id=session_user_id)
    except User.DoesNotExist:
        request.session.flush()
        return redirect('login')

    # If a target email is provided, only admins may export other users
    if target_email:
        if not session_user.role or session_user.role.name != 'Administrator':
            return HttpResponse('Admin permission required', status=403)
        try:
            user = User.objects.get(email=target_email)
        except User.DoesNotExist:
            return HttpResponse('User not found', status=404)
    else:
        # No target: default behavior — allow VIP users and Admins to export their own data
        if not session_user.role or session_user.role.name not in ['VIP Anwender', 'Administrator']:
            messages.error(request, f'Nur VIP-Benutzer und Administratoren können Daten exportieren. Ihre Rolle: {session_user.role.name if session_user.role else "Keine"}')
            return redirect('startseite')
        user = session_user

    # Collect user data (exclude password)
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

    filename = f'timepilot_data_{user.email}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
    response = HttpResponse(content_type='application/json')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    json.dump(user_data, response, indent=2, ensure_ascii=False)
    return response


@require_http_methods(["POST"])
def import_user_data(request):
    """Import user data from JSON file.

    - Regular VIP users may import into their own account.
    - Administrators may import into any user's account by supplying `target_email` POST field.
    """
    session_user_id = request.session.get('user_id')
    if not session_user_id:
        return redirect('login')

    try:
        session_user = User.objects.get(id=session_user_id)
    except User.DoesNotExist:
        request.session.flush()
        return redirect('login')

    target_email = request.POST.get('target_email')
    # Determine target user
    if target_email:
        # Only admins can specify a target email
        if not session_user.role or session_user.role.name != 'Administrator':
            return HttpResponse('Admin permission required', status=403)
        try:
            user = User.objects.get(email=target_email)
        except User.DoesNotExist:
            messages.error(request, 'Zielbenutzer nicht gefunden.')
            return redirect('arbeitsberichte_liste')
    else:
        # No target provided: VIP users and Admins import into their own account
        if not session_user.role or session_user.role.name not in ['VIP Anwender', 'Administrator']:
            messages.error(request, 'Nur VIP-Benutzer und Administratoren können Daten importieren.')
            return redirect('startseite')
        user = session_user

    # Check if file was uploaded
    if 'data_file' not in request.FILES:
        messages.error(request, 'Keine Datei hochgeladen.')
        return redirect('arbeitsberichte_liste')

    file = request.FILES['data_file']

    try:
        # Read and parse JSON
        data = json.load(file)

        # Validate structure
        if 'arbeitsberichte' not in data:
            messages.error(request, 'Ungültiges Dateiformat: "arbeitsberichte" nicht gefunden.')
            return redirect('arbeitsberichte_liste')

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

    return redirect('arbeitsberichte_liste')