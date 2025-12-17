from django.shortcuts import render
from mainapp.models import User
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
