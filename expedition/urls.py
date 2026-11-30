"""
Unit II: Views and URLs.

`path()` uses converters such as <int:pk> / <slug:slug>; `re_path()` shows the
older regular-expression style. Both can point at the same view.
"""

from django.urls import path, re_path

from . import views

app_name = 'expedition'

urlpatterns = [
    path('', views.home, name='home'),
    path('health/', views.health_check, name='health_check'),

    # Services
    path('services/', views.service_list, name='service_list'),
    path('services/<slug:slug>/', views.service_detail, name='service_detail'),

    # Expeditions
    path('expeditions/', views.expedition_list, name='expedition_list'),
    path('expeditions/new/', views.expedition_create, name='expedition_create'),
    path('expeditions/<int:pk>/edit/', views.expedition_update, name='expedition_update'),
    path('expeditions/<int:pk>/delete/', views.expedition_delete, name='expedition_delete'),
    path('expeditions/<int:pk>/', views.expedition_detail, name='expedition_detail'),
    # The same view, reachable through a regular expression instead of a converter.
    re_path(r'^expeditions/(?P<pk>\d+)/$', views.expedition_detail, name='expedition_detail_regex'),

    # Assets
    path('assets/', views.asset_list, name='asset_list'),
    path('assets/new/', views.asset_create, name='asset_create'),
    path('assets/<int:pk>/edit/', views.asset_update, name='asset_update'),
    path('assets/<int:pk>/delete/', views.asset_delete, name='asset_delete'),
    path('assets/<int:pk>/', views.asset_detail, name='asset_detail'),

    # Cargo, crew and bases
    path('cargo/', views.cargo_list, name='cargo_list'),
    path('cargo/new/', views.cargo_create, name='cargo_create'),
    path('cargo/<int:pk>/edit/', views.cargo_update, name='cargo_update'),
    path('cargo/<int:pk>/delete/', views.cargo_delete, name='cargo_delete'),
    path('cargo/<int:pk>/', views.cargo_detail, name='cargo_detail'),
    path('crew/', views.personnel_list, name='personnel_list'),
    path('bases/', views.basecamp_list, name='basecamp_list'),
    path('bases/<int:pk>/', views.basecamp_detail, name='basecamp_detail'),

    # Search, contact, dashboard
    path('search/', views.global_search, name='search'),
    path('contact/', views.contact, name='contact'),
    path('dashboard/', views.dashboard, name='dashboard'),

    # Authentication and cookies
    path('accounts/login/', views.login_view, name='login'),
    path('accounts/logout/', views.logout_view, name='logout'),
    path('accounts/register/', views.register_view, name='register'),
    path('accounts/theme/', views.set_theme, name='set_theme'),
]
