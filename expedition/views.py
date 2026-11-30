"""
Unit II / III / IV / VI: views, URLs, responses, templates, forms and auth.

Function based views are used on purpose: every step (request -> logic ->
context -> response) stays visible, which matches the syllabus.
"""

import logging

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (
    AssetForm,
    CargoForm,
    ContactForm,
    ExpeditionForm,
    RememberLoginForm,
    RegisterForm,
    SearchForm,
)
from .models import Asset, BaseCamp, Cargo, Expedition, Personnel, Service

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def paginate(request, queryset, per_page=8):
    """Return the Page object requested by ?page= (ORM + request.GET)."""
    page_number = request.GET.get('page')
    return Paginator(queryset, per_page).get_page(page_number)


def count_visit(request):
    """Unit VI: keep a small counter in the server side session."""
    request.session['visits'] = int(request.session.get('visits', 0)) + 1
    request.session['last_visit'] = timezone.now().isoformat(timespec='seconds')
    return request.session['visits']


# ---------------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------------
def home(request):
    """Landing page whose layout follows the reference logistics site."""
    visits = count_visit(request)

    context = {
        'services': Service.objects.filter(is_featured=True)[:6],
        'recent_expeditions': Expedition.objects.select_related('base_camp', 'leader')[:4],
        'featured_assets': Asset.objects.select_related('category', 'base_camp')
                                .filter(status=Asset.STATUS_READY)[:3],
        'main_base': BaseCamp.objects.filter(status=BaseCamp.STATUS_ACTIVE).first(),
        'stats': {
            'expeditions': Expedition.objects.count(),
            'active': Expedition.objects.filter(status=Expedition.STATUS_ACTIVE).count(),
            'assets': Asset.objects.count(),
            'cargo': Cargo.objects.count(),
            'tonnes': Cargo.objects.aggregate(total=Sum('weight_kg'))['total'] or 0,
            'people': Personnel.objects.count(),
        },
        'visits': visits,
    }
    response = render(request, 'expedition/home.html', context)
    # Unit VI: a cookie lives in the browser; a session lives on the server.
    if 'polar_visits' not in request.COOKIES:
        response.set_cookie('polar_visits', str(visits), max_age=60 * 60 * 24 * 30,
                            httponly=True, samesite='Lax')
    return response


def health_check(request):
    """A tiny HTTP request/response example used in class demonstrations."""
    text = (f'Method: {request.method}\nPath: {request.path}\n'
            f'User-Agent: {request.META.get("HTTP_USER_AGENT", "unknown")}\n'
            'Status: OK')
    return HttpResponse(text, content_type='text/plain; charset=utf-8')


def service_list(request):
    services = Service.objects.all()
    return render(request, 'expedition/services.html', {'services': services})


def service_detail(request, slug):
    service = get_object_or_404(Service, slug=slug)
    return render(request, 'expedition/service_detail.html', {'service': service})


# ---------------------------------------------------------------------------
# Expeditions
# ---------------------------------------------------------------------------
@login_required
@permission_required('expedition.view_expedition', raise_exception=True)
def expedition_list(request):
    form = SearchForm(request.GET or None, status_choices=Expedition.STATUS_CHOICES)
    expeditions = Expedition.objects.select_related('base_camp', 'leader')
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    if query:
        expeditions = expeditions.filter(
            Q(name__icontains=query) | Q(code__icontains=query) |
            Q(destination__icontains=query)
        )
        request.session['last_search'] = query
    if status:
        expeditions = expeditions.filter(status=status)
    return render(request, 'expedition/expeditions.html', {
        'expeditions': paginate(request, expeditions),
        'form': form,
        'query': query,
        'status_filter': status,
        'total': expeditions.count(),
    })


@login_required
@permission_required('expedition.view_expedition', raise_exception=True)
def expedition_detail(request, pk):
    expedition = get_object_or_404(
        Expedition.objects.select_related('base_camp', 'leader'), pk=pk
    )
    return render(request, 'expedition/expedition_detail.html', {
        'expedition': expedition,
        'assets': expedition.assets.select_related('category', 'base_camp'),
        'cargo_list': expedition.cargo.all(),
        'team': expedition.personnel.all(),
        'cargo_weight': expedition.cargo.aggregate(total=Sum('weight_kg'))['total'] or 0,
    })


@permission_required('expedition.add_expedition', raise_exception=True)
def expedition_create(request):
    if request.method == 'POST':
        form = ExpeditionForm(request.POST)
        if form.is_valid():
            expedition = form.save()
            logger.info('Expedition created: %s by %s', expedition.code, request.user)
            return redirect(expedition.get_absolute_url())
    else:
        form = ExpeditionForm()
    return render(request, 'expedition/form.html', {
        'form': form, 'title': 'New expedition', 'cancel_url': reverse('expedition:expedition_list'),
    })


@permission_required('expedition.change_expedition', raise_exception=True)
def expedition_update(request, pk):
    expedition = get_object_or_404(Expedition, pk=pk)
    if request.method == 'POST':
        form = ExpeditionForm(request.POST, instance=expedition)
        if form.is_valid():
            form.save()
            return redirect(expedition.get_absolute_url())
    else:
        form = ExpeditionForm(instance=expedition)
    return render(request, 'expedition/form.html', {
        'form': form, 'title': f'Edit {expedition.code}',
        'cancel_url': expedition.get_absolute_url(),
    })


@require_POST
@permission_required('expedition.delete_expedition', raise_exception=True)
def expedition_delete(request, pk):
    expedition = get_object_or_404(Expedition, pk=pk)
    expedition.delete()
    return redirect('expedition:expedition_list')


# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------
@login_required
@permission_required('expedition.view_asset', raise_exception=True)
def asset_list(request):
    form = SearchForm(request.GET or None, status_choices=Asset.STATUS_CHOICES)
    assets = Asset.objects.select_related('category', 'base_camp', 'expedition', 'assigned_to')
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    if query:
        assets = assets.filter(
            Q(name__icontains=query) | Q(tag__icontains=query) |
            Q(category__name__icontains=query)
        )
        request.session['last_search'] = query
    if status:
        assets = assets.filter(status=status)
    return render(request, 'expedition/assets.html', {
        'assets': paginate(request, assets, per_page=10),
        'form': form,
        'query': query,
        'status_filter': status,
        'total': assets.count(),
        'ready': assets.filter(status=Asset.STATUS_READY).count(),
        'in_use': assets.filter(status=Asset.STATUS_IN_USE).count(),
    })


@login_required
@permission_required('expedition.view_asset', raise_exception=True)
def asset_detail(request, pk):
    asset = get_object_or_404(
        Asset.objects.select_related('category', 'base_camp', 'expedition', 'assigned_to'),
        pk=pk,
    )
    return render(request, 'expedition/asset_detail.html', {'asset': asset})


@permission_required('expedition.add_asset', raise_exception=True)
def asset_create(request):
    if request.method == 'POST':
        form = AssetForm(request.POST)
        if form.is_valid():
            asset = form.save()
            logger.info('Asset created: %s by %s', asset.tag, request.user)
            return redirect(asset.get_absolute_url())
    else:
        form = AssetForm()
    return render(request, 'expedition/form.html', {
        'form': form, 'title': 'Register a new asset',
        'cancel_url': reverse('expedition:asset_list'),
    })


@permission_required('expedition.change_asset', raise_exception=True)
def asset_update(request, pk):
    asset = get_object_or_404(Asset, pk=pk)
    if request.method == 'POST':
        form = AssetForm(request.POST, instance=asset)
        if form.is_valid():
            form.save()
            return redirect(asset.get_absolute_url())
    else:
        form = AssetForm(instance=asset)
    return render(request, 'expedition/form.html', {
        'form': form, 'title': f'Edit {asset.tag}',
        'cancel_url': asset.get_absolute_url(),
    })


@require_POST
@permission_required('expedition.delete_asset', raise_exception=True)
def asset_delete(request, pk):
    asset = get_object_or_404(Asset, pk=pk)
    tag = asset.tag
    asset.delete()
    logger.info('Asset deleted: %s by %s', tag, request.user)
    return redirect('expedition:asset_list')


# ---------------------------------------------------------------------------
# Cargo, people and bases
# ---------------------------------------------------------------------------
@login_required
@permission_required('expedition.view_cargo', raise_exception=True)
def cargo_list(request):
    form = SearchForm(request.GET or None, status_choices=Cargo.STATUS_CHOICES)
    cargo = Cargo.objects.select_related('expedition')
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    if query:
        cargo = cargo.filter(
            Q(reference__icontains=query) | Q(description__icontains=query) |
            Q(destination__icontains=query)
        )
    if status:
        cargo = cargo.filter(status=status)
    return render(request, 'expedition/cargo_list.html', {
        'cargo_list': paginate(request, cargo, per_page=10),
        'form': form, 'query': query, 'status_filter': status, 'total': cargo.count(),
    })


@login_required
@permission_required('expedition.view_cargo', raise_exception=True)
def cargo_detail(request, pk):
    cargo = get_object_or_404(Cargo.objects.select_related('expedition'), pk=pk)
    return render(request, 'expedition/cargo_detail.html', {'cargo': cargo})


@login_required
@permission_required('expedition.add_cargo', raise_exception=True)
def cargo_create(request):
    if request.method == 'POST':
        form = CargoForm(request.POST)
        if form.is_valid():
            cargo = form.save()
            return redirect(cargo.get_absolute_url())
    else:
        form = CargoForm(initial={'reference': f'CR-{timezone.now().year}-'})
    return render(request, 'expedition/form.html', {
        'form': form, 'title': 'Book a cargo shipment',
        'cancel_url': reverse('expedition:cargo_list'),
    })


@login_required
@permission_required('expedition.change_cargo', raise_exception=True)
def cargo_update(request, pk):
    cargo = get_object_or_404(Cargo, pk=pk)
    if request.method == 'POST':
        form = CargoForm(request.POST, instance=cargo)
        if form.is_valid():
            form.save()
            logger.info('Cargo updated: %s by %s', cargo.reference, request.user)
            return redirect(cargo.get_absolute_url())
    else:
        form = CargoForm(instance=cargo)
    return render(request, 'expedition/form.html', {
        'form': form, 'title': f'Edit {cargo.reference}',
        'cancel_url': cargo.get_absolute_url(),
    })


@require_POST
@login_required
@permission_required('expedition.delete_cargo', raise_exception=True)
def cargo_delete(request, pk):
    cargo = get_object_or_404(Cargo, pk=pk)
    reference = cargo.reference
    cargo.delete()
    logger.info('Cargo deleted: %s by %s', reference, request.user)
    return redirect('expedition:cargo_list')


@login_required
@permission_required('expedition.view_personnel', raise_exception=True)
def personnel_list(request):
    people = Personnel.objects.select_related('expedition', 'base_camp')
    role = request.GET.get('role', '')
    if role:
        people = people.filter(role=role)
    return render(request, 'expedition/personnel.html', {
        'people': people,
        'roles': Personnel.ROLE_CHOICES,
        'role_filter': role,
    })


@login_required
@permission_required('expedition.view_basecamp', raise_exception=True)
def basecamp_list(request):
    bases = BaseCamp.objects.annotate(
        expedition_count=Count('expeditions', distinct=True),
        total_assets=Count('assets', distinct=True),
    )
    return render(request, 'expedition/basecamps.html', {'bases': bases})


@login_required
@permission_required('expedition.view_basecamp', raise_exception=True)
def basecamp_detail(request, pk):
    base = get_object_or_404(BaseCamp, pk=pk)
    return render(request, 'expedition/basecamp_detail.html', {
        'base': base,
        'expeditions': base.expeditions.select_related('leader'),
        'assets': base.assets.select_related('category')[:10],
        'people': base.personnel.select_related('expedition'),
    })


# ---------------------------------------------------------------------------
# Search, contact and dashboard
# ---------------------------------------------------------------------------
@login_required
def global_search(request):
    can_search_expeditions = request.user.has_perm('expedition.view_expedition')
    can_search_assets = request.user.has_perm('expedition.view_asset')
    can_search_cargo = request.user.has_perm('expedition.view_cargo')
    can_search_people = request.user.has_perm('expedition.view_personnel')
    if not any((can_search_expeditions, can_search_assets, can_search_cargo)):
        raise PermissionDenied

    query = request.GET.get('q', '').strip()
    results = {'expeditions': [], 'assets': [], 'cargo': [], 'people': []}
    if query:
        request.session['last_search'] = query
        results = {
            'expeditions': Expedition.objects.filter(
                Q(name__icontains=query) | Q(code__icontains=query)
            )[:5] if can_search_expeditions else [],
            'assets': Asset.objects.filter(
                Q(name__icontains=query) | Q(tag__icontains=query)
            )[:5] if can_search_assets else [],
            'cargo': Cargo.objects.filter(
                Q(reference__icontains=query) | Q(description__icontains=query)
            )[:5] if can_search_cargo else [],
            'people': Personnel.objects.filter(
                full_name__icontains=query
            )[:5] if can_search_people else [],
        }
    return render(request, 'expedition/search.html', {
        'query': query, 'results': results,
        'has_results': any(results.values()),
    })


def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            # PRG: never leave the POST as the final request.
            request.session['contact_flash'] = (
                f'Thanks {form.cleaned_data["name"]}, your message has been logged.'
            )
            return redirect('expedition:contact')
    else:
        form = ContactForm()
    # A session-based flash message: read it once, then remove it.
    flash = request.session.pop('contact_flash', None)
    return render(request, 'expedition/contact.html', {
        'form': form,
        'flash': flash,
    })


@login_required
def dashboard(request):
    user = request.user
    return render(request, 'expedition/dashboard.html', {
        'my_expeditions': Expedition.objects.filter(leader=user).select_related('base_camp'),
        'my_assets': Asset.objects.filter(assigned_to=user).select_related('category', 'base_camp'),
        'my_cargo': Cargo.objects.filter(expedition__leader=user)[:5],
        'session_visits': request.session.get('visits', 0),
        'last_visit': request.session.get('last_visit', 'never'),
        'last_search': request.session.get('last_search', '-'),
        'browser_visits': request.COOKIES.get('polar_visits', '-'),
    })


# ---------------------------------------------------------------------------
# Unit VI: users, login, logout, registration and cookies
# ---------------------------------------------------------------------------
def login_view(request):
    if request.user.is_authenticated:
        return redirect('expedition:dashboard')
    if request.method == 'POST':
        form = RememberLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            request.session['display_name'] = user.get_full_name() or user.username
            next_url = request.POST.get('next') or reverse('expedition:dashboard')
            if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
                next_url = reverse('expedition:dashboard')
            response = HttpResponseRedirect(next_url)
            if form.cleaned_data.get('remember_me'):
                response.set_cookie('polar_remember', user.username,
                                    max_age=60 * 60 * 24 * 30, samesite='Lax')
            return response
    else:
        form = RememberLoginForm(request)
    return render(request, 'expedition/login.html', {
        'form': form, 'next': request.GET.get('next', ''),
    })


@login_required
def logout_view(request):
    logout(request)
    return redirect('expedition:home')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('expedition:dashboard')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Unit V/VI: new accounts join the low-privilege "Field Crew" group.
            crew_group = Group.objects.filter(name='Field Crew').first()
            if crew_group:
                user.groups.add(crew_group)
            login(request, user)
            request.session['display_name'] = user.get_full_name() or user.username
            return redirect('expedition:dashboard')
    else:
        form = RegisterForm()
    return render(request, 'expedition/register.html', {'form': form})


@require_POST
def set_theme(request):
    """Write a preference cookie and bounce back to the previous page."""
    theme = request.POST.get('theme', 'light')
    response = HttpResponseRedirect(request.META.get('HTTP_REFERER') or reverse('expedition:home'))
    if theme in ('light', 'dark'):
        response.set_cookie('polar_theme', theme, max_age=60 * 60 * 24 * 365, samesite='Lax')
    return response


# ---------------------------------------------------------------------------
# Unit II: error handling (wired in polar_expedition/urls.py)
# ---------------------------------------------------------------------------
def error_404(request, exception):
    return render(request, 'expedition/404.html', status=404)


def error_403(request, exception):
    return render(request, 'expedition/403.html', status=403)


def error_500(request):
    return render(request, 'expedition/500.html', status=500)
