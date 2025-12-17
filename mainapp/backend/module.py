from django.shortcuts import  redirect
from django.views.decorators.http import require_http_methods
from mainapp.models import User, Module
from django.contrib import messages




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

