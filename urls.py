"""
Unit I / II: the project URL configuration.

The project includes the app's URLs and registers custom error handlers.
"""

from django.contrib import admin
from django.urls import include, path

from expedition import views

handler404 = views.error_404
handler403 = views.error_403
handler500 = views.error_500

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('expedition.urls')),
]
