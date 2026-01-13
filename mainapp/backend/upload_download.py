
from django.shortcuts import  redirect
from django.http import  HttpResponse
from django.views.decorators.http import require_http_methods
import json
import csv

from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom import minidom
from mainapp.models import User, Module, Arbeitsbericht
from django.contrib import messages
from datetime import datetime

@require_http_methods(["GET"])
def export_user_data(request):
    """Export user data as JSON, CSV, or XML.

    - Regular VIP users may export their own data.
    - Administrators may export any user's data by supplying `email` GET parameter.
    - Format can be specified via `format` GET parameter (json, csv, xml). Default is json.
    """
    session_user_id = request.session.get('user_id')
    if not session_user_id:
        return redirect('login')

    # Determine if admin requested another user's export
    target_email = request.GET.get('email')
    export_format = request.GET.get('format', 'json').lower()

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

    # Collect arbeitsberichte
    arbeitsberichte = Arbeitsbericht.objects.filter(user=user).order_by('datum')

    # Export based on format
    if export_format == 'csv':
        return _export_csv(user, arbeitsberichte)
    elif export_format == 'xml':
        return _export_xml(user, arbeitsberichte)
    else:  # default to json
        return _export_json(user, arbeitsberichte)


def _export_json(user, arbeitsberichte):
    """Export data as JSON."""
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


def _export_csv(user, arbeitsberichte):
    """Export data as CSV."""
    filename = f'timepilot_data_{user.email}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Add BOM for Excel compatibility
    response.write('\ufeff')
    
    writer = csv.writer(response)
    
    # Header
    writer.writerow(['Datum', 'Modul', 'Dauer (Minuten)', 'Bericht'])
    
    # Data rows
    for bericht in arbeitsberichte:
        writer.writerow([
            bericht.datum.strftime('%d.%m.%Y'),
            bericht.modul.name,
            bericht.minuten,
            bericht.bericht
        ])
    
    return response


def _export_xml(user, arbeitsberichte):
    """Export data as XML."""
    # Create root element
    root = Element('timepilot_data')
    
    # User info
    user_elem = SubElement(root, 'user')
    SubElement(user_elem, 'first_name').text = user.first_name
    SubElement(user_elem, 'last_name').text = user.last_name
    SubElement(user_elem, 'email').text = user.email
    SubElement(user_elem, 'role').text = user.role.name if user.role else ''
    
    # Arbeitsberichte
    berichte_elem = SubElement(root, 'arbeitsberichte')
    for bericht in arbeitsberichte:
        bericht_elem = SubElement(berichte_elem, 'arbeitsbericht')
        SubElement(bericht_elem, 'id').text = str(bericht.id)
        SubElement(bericht_elem, 'datum').text = bericht.datum.isoformat()
        SubElement(bericht_elem, 'modul').text = bericht.modul.name
        SubElement(bericht_elem, 'minuten').text = str(bericht.minuten)
        SubElement(bericht_elem, 'bericht').text = bericht.bericht
    
    # Pretty print XML
    xml_str = minidom.parseString(tostring(root, encoding='utf-8')).toprettyxml(indent='  ', encoding='utf-8')
    
    filename = f'timepilot_data_{user.email}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xml'
    response = HttpResponse(content_type='application/xml')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write(xml_str)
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