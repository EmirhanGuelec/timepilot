from django.shortcuts import render, redirect


def index(request):
    # keep compatibility: redirect root index to startseite
    return redirect('startseite')


def startseite(request):
    return render(request, 'mainapp/startseite.html')


def impressum(request):
    return render(request, 'mainapp/impressum.html')


def profilseite(request):
    return render(request, 'mainapp/profilseite.html')

# Create your views here.
