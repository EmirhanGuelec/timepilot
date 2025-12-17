from mainapp.models import User, Role, Module, Arbeitsbericht
from django.shortcuts import render
import json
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

