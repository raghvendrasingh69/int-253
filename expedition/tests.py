"""
Unit III / IV / V / VI: automated tests.

Run with: python manage.py test expedition -v 2
"""

from datetime import date, timedelta

from django.contrib.auth.models import Group, Permission, User
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.test import TestCase
from django.urls import resolve, reverse

from .forms import AssetForm, ContactForm, ExpeditionForm, SearchForm
from .models import Asset, AssetCategory, BaseCamp, Cargo, Expedition, Personnel, Service
from .views import home


class BaseDataMixin:
    """Small fixture shared by several test classes."""

    def make_data(self):
        self.camp = BaseCamp.objects.create(
            name='McMurdo Station', code='MCM', region='Ross Island',
            latitude=-77.84632, longitude=166.67605,
        )
        self.category = AssetCategory.objects.create(name='Vehicles', slug='vehicles')
        self.expedition = Expedition.objects.create(
            name='Aurora Ice Core', code='POL-2401', destination='Dome C',
            base_camp=self.camp, start_date=date.today(),
            end_date=date.today() + timedelta(days=10),
        )
        self.asset = Asset.objects.create(
            name='Tracked hauler', tag='PX-1001', category=self.category,
            base_camp=self.camp, expedition=self.expedition,
        )
        self.service = Service.objects.create(
            name='Ice Road Transport', slug='ice-road', tagline='Reliable ice roads',
            description='Convoy delivery over the glacier.',
        )

    def make_user(self, username='manager', with_permissions=True):
        user = User.objects.create_user(username=username, password='Polar@2026')
        if with_permissions:
            user.user_permissions.set(
                Permission.objects.filter(content_type__app_label='expedition')
            )
        return user


class ModelTests(BaseDataMixin, TestCase):
    def setUp(self):
        self.make_data()

    def test_string_representations(self):
        self.assertIn('MCM', str(self.camp))
        self.assertIn('PX-1001', str(self.asset))
        self.assertIn('POL-2401', str(self.expedition))

    def test_get_absolute_url_uses_primary_key(self):
        self.assertEqual(self.asset.get_absolute_url(), reverse('expedition:asset_detail', args=[self.asset.pk]))
        self.assertEqual(self.expedition.get_absolute_url(), reverse('expedition:expedition_detail', args=[self.expedition.pk]))

    def test_duration_days(self):
        self.assertEqual(self.expedition.duration_days, 11)

    def test_expedition_clean_rejects_reversed_dates(self):
        bad = Expedition(
            name='Bad', code='POL-0001', destination='Pole', base_camp=self.camp,
            start_date=date(2026, 5, 2), end_date=date(2026, 5, 1),
        )
        with self.assertRaises(ValidationError):
            bad.clean()

    def test_asset_clean_requires_expedition_when_in_use(self):
        asset = Asset(name='Radio', tag='PX-1002', category=self.category,
                      base_camp=self.camp, status=Asset.STATUS_IN_USE)
        with self.assertRaises(ValidationError):
            asset.clean()

    def test_foreign_keys_are_visible_from_related_objects(self):
        self.assertEqual(list(self.camp.expeditions.all()), [self.expedition])
        self.assertEqual(list(self.expedition.assets.all()), [self.asset])

    def test_reverse_relations_and_orm_aggregation(self):
        Cargo.objects.create(reference='CR-1', expedition=self.expedition,
                             description='Fuel', origin='A', destination='B',
                             weight_kg=100, sender_name='Depot')
        self.assertEqual(self.expedition.cargo.count(), 1)
        self.assertEqual(Cargo.objects.aggregate(total=Sum('weight_kg'))['total'], 100)


class FormTests(BaseDataMixin, TestCase):
    def setUp(self):
        self.make_data()

    def test_asset_form_normalises_tag(self):
        form = AssetForm(data={
            'name': 'Snow cat', 'tag': 'px-2001', 'category': self.category.pk,
            'base_camp': self.camp.pk, 'status': Asset.STATUS_READY,
            'condition': Asset.CONDITION_GOOD, 'value_usd': '1200',
        })
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['tag'], 'PX-2001')

    def test_asset_form_rejects_bad_tag_and_negative_value(self):
        form = AssetForm(data={
            'name': 'Snow cat', 'tag': 'XX-1', 'category': self.category.pk,
            'base_camp': self.camp.pk, 'status': Asset.STATUS_READY,
            'condition': Asset.CONDITION_GOOD, 'value_usd': '-5',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('tag', form.errors)
        self.assertIn('value_usd', form.errors)

    def test_expedition_form_validates_model_dates(self):
        form = ExpeditionForm(data={
            'name': 'Bad', 'code': 'pol-9', 'destination': 'Pole',
            'base_camp': self.camp.pk, 'start_date': '2026-06-02',
            'end_date': '2026-06-01', 'status': Expedition.STATUS_PLANNING,
        })
        self.assertFalse(form.is_valid())
        self.assertIn('end_date', form.errors)

    def test_contact_form_minimum_message_length(self):
        form = ContactForm(data={'name': 'A', 'email': 'a@example.com',
                                 'subject': 'Hi', 'message': 'too short'})
        self.assertFalse(form.is_valid())
        self.assertIn('message', form.errors)

    def test_search_form_accepts_dynamic_status_choices(self):
        form = SearchForm(data={'q': 'aurora', 'status': 'ACTIVE'},
                          status_choices=Expedition.STATUS_CHOICES)
        self.assertTrue(form.is_valid(), form.errors)


class PublicViewTests(BaseDataMixin, TestCase):
    def setUp(self):
        self.make_data()

    def test_home_uses_template_inheritance_and_context(self):
        response = self.client.get(reverse('expedition:home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'expedition/home.html')
        self.assertTemplateUsed(response, 'expedition/base.html')
        self.assertContains(response, 'Ice Road Transport')
        self.assertEqual(response.context['stats']['expeditions'], 1)

    def test_home_sets_cookie_and_session_counter(self):
        response = self.client.get(reverse('expedition:home'))
        self.assertEqual(response.cookies['polar_visits'].value, '1')
        self.assertEqual(self.client.session['visits'], 1)
        self.client.get(reverse('expedition:home'))
        self.assertEqual(self.client.session['visits'], 2)

    def test_health_check_returns_plain_text_http_response(self):
        response = self.client.get(reverse('expedition:health_check'))
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Method: GET', response.content)

    def test_service_detail_with_slug_parameter(self):
        url = reverse('expedition:service_detail', args=['ice-road'])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ice Road Transport')

    def test_regex_url_maps_to_the_same_detail_view(self):
        self.client.force_login(self.make_user('viewer', with_permissions=True))
        match = resolve(f'/expeditions/{self.expedition.pk}/')
        self.assertEqual(match.func.__name__, 'expedition_detail')
        self.assertEqual(match.url_name, 'expedition_detail')
        regex_response = self.client.get(
            reverse('expedition:expedition_detail_regex', args=[self.expedition.pk])
        )
        self.assertEqual(regex_response.status_code, 200)
        self.assertContains(regex_response, 'Aurora Ice Core')

    def test_expedition_list_filters_with_get(self):
        self.client.force_login(self.make_user('viewer', with_permissions=True))
        response = self.client.get(reverse('expedition:expedition_list'), {'q': 'aurora'})
        self.assertContains(response, 'Aurora Ice Core')
        self.assertEqual(list(response.context['expeditions']), [self.expedition])
        self.assertEqual(self.client.session['last_search'], 'aurora')

    def test_asset_list_and_detail(self):
        self.client.force_login(self.make_user('viewer', with_permissions=True))
        listing = self.client.get(reverse('expedition:asset_list'))
        self.assertContains(listing, 'PX-1001')
        detail = self.client.get(self.asset.get_absolute_url())
        self.assertContains(detail, 'Tracked hauler')

    def test_basecamp_list_annotates_related_counts(self):
        self.client.force_login(self.make_user('viewer', with_permissions=True))
        response = self.client.get(reverse('expedition:basecamp_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'McMurdo Station')
        self.assertEqual(response.context['bases'][0].total_assets, 1)

    def test_missing_page_uses_custom_404_template(self):
        response = self.client.get('/this-route-does-not-exist/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, 'expedition/404.html')

    def test_global_search_finds_assets(self):
        self.client.force_login(self.make_user('viewer', with_permissions=True))
        response = self.client.get(reverse('expedition:search'), {'q': 'PX-1001'})
        self.assertContains(response, 'Tracked hauler')

    def test_contact_post_redirects_and_flash_is_read_once(self):
        response = self.client.post(reverse('expedition:contact'), {
            'name': 'Sam', 'email': 'sam@example.com', 'subject': 'Route',
            'message': 'We need a convoy to the plateau next week.',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('expedition:contact'))
        follow = self.client.get(reverse('expedition:contact'))
        self.assertContains(follow, 'Thanks Sam')
        second = self.client.get(reverse('expedition:contact'))
        self.assertNotContains(second, 'Thanks Sam')


class FormAndPermissionViewTests(BaseDataMixin, TestCase):
    def setUp(self):
        self.make_data()
        self.manager = self.make_user()

    def test_anonymous_create_asset_denied(self):
        response = self.client.get(reverse('expedition:asset_create'))
        self.assertEqual(response.status_code, 403)

    def test_permission_denied_uses_custom_403_template(self):
        crew = self.make_user('crew', with_permissions=False)
        self.client.force_login(crew)
        response = self.client.get(reverse('expedition:asset_create'))
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, 'expedition/403.html')

    def test_authenticated_manager_can_create_asset_and_is_redirected(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse('expedition:asset_create'), {
            'name': 'Rescue sled', 'tag': 'px-3003', 'category': self.category.pk,
            'base_camp': self.camp.pk, 'expedition': self.expedition.pk,
            'status': Asset.STATUS_READY, 'condition': Asset.CONDITION_EXCELLENT,
            'value_usd': '999.50', 'notes': 'Checked.',
        })
        self.assertEqual(response.status_code, 302)
        asset = Asset.objects.get(tag='PX-3003')
        self.assertRedirects(response, asset.get_absolute_url())
        self.assertEqual(asset.value_usd, 999.5)

    def test_admin_is_available_to_staff(self):
        self.manager.is_staff = True
        self.manager.is_superuser = True
        self.manager.save()
        self.client.force_login(self.manager)
        response = self.client.get('/admin/expedition/asset/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'PX-1001')

    def test_invalid_post_rerenders_form_with_errors(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse('expedition:asset_create'), {
            'name': 'Bad', 'tag': 'wrong', 'category': self.category.pk,
            'base_camp': self.camp.pk, 'status': Asset.STATUS_READY,
            'condition': Asset.CONDITION_GOOD, 'value_usd': '0',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Asset tags must start')

    def test_csrf_token_present_on_post_forms(self):
        response = self.client.get(reverse('expedition:contact'))
        self.assertContains(response, 'csrfmiddlewaretoken')

    def test_crew_is_restricted_to_crew_and_basecamp_pages(self):
        crew = self.make_user('crew_member', with_permissions=False)
        crew.user_permissions.set(
            Permission.objects.filter(
                content_type__app_label='expedition',
                codename__in=['view_basecamp', 'view_personnel'],
            )
        )
        self.client.force_login(crew)
        self.assertEqual(self.client.get(reverse('expedition:personnel_list')).status_code, 200)
        self.assertEqual(self.client.get(reverse('expedition:basecamp_list')).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('expedition:basecamp_detail', args=[self.camp.pk])).status_code,
            200,
        )
        dashboard_page = self.client.get(reverse('expedition:dashboard'))
        self.assertEqual(dashboard_page.status_code, 200)
        self.assertNotContains(dashboard_page, reverse('expedition:cargo_list'))
        self.assertNotContains(dashboard_page, reverse('expedition:asset_list'))
        self.assertNotContains(dashboard_page, reverse('expedition:expedition_list'))

        cargo = Cargo.objects.create(
            reference='CR-2026-1', expedition=self.expedition, description='Supplies',
            origin='A', destination='B', weight_kg=10, sender_name='Depot',
        )
        forbidden_urls = [
            reverse('expedition:expedition_list'),
            reverse('expedition:expedition_detail', args=[self.expedition.pk]),
            reverse('expedition:asset_list'),
            reverse('expedition:asset_detail', args=[self.asset.pk]),
            reverse('expedition:cargo_list'),
            reverse('expedition:cargo_detail', args=[cargo.pk]),
            reverse('expedition:cargo_create'),
            reverse('expedition:cargo_update', args=[cargo.pk]),
            reverse('expedition:search'),
            reverse('expedition:asset_create'),
            reverse('expedition:expedition_create'),
        ]
        for url in forbidden_urls:
            self.assertEqual(self.client.get(url).status_code, 403, f'Expected 403 for {url}')

    def test_dispatcher_role_allows_cargo_workflow_and_blocks_manager_and_crew_pages(self):
        dispatcher = self.make_user('dispatcher_user', with_permissions=False)
        dispatcher.user_permissions.set(
            Permission.objects.filter(
                content_type__app_label='expedition',
                codename__in=['add_cargo', 'change_cargo', 'view_cargo', 'view_expedition', 'view_asset'],
            )
        )
        self.client.force_login(dispatcher)
        self.assertEqual(self.client.get(reverse('expedition:asset_create')).status_code, 403)
        self.assertEqual(self.client.get(reverse('expedition:expedition_create')).status_code, 403)
        self.assertEqual(self.client.get(reverse('expedition:personnel_list')).status_code, 403)
        self.assertEqual(self.client.get(reverse('expedition:basecamp_list')).status_code, 403)

        cargo_page = self.client.get(reverse('expedition:cargo_list'))
        self.assertContains(cargo_page, reverse('expedition:cargo_create'))
        self.assertNotContains(cargo_page, reverse('expedition:personnel_list'))
        response = self.client.post(reverse('expedition:cargo_create'), {
            'reference': 'CR-2026-99',
            'expedition': self.expedition.pk,
            'description': 'Medical kits',
            'origin': 'McMurdo',
            'destination': 'Dome C',
            'weight_kg': '50.00',
            'sender_name': 'NORTHSTAR Depot',
            'status': Cargo.STATUS_BOOKED,
        })
        self.assertEqual(response.status_code, 302)
        cargo = Cargo.objects.get(reference='CR-2026-99')
        edit_page = self.client.get(reverse('expedition:cargo_update', args=[cargo.pk]))
        self.assertEqual(edit_page.status_code, 200)
        delete_resp = self.client.post(reverse('expedition:cargo_delete', args=[cargo.pk]))
        self.assertEqual(delete_resp.status_code, 403)

    def test_manager_has_full_functions_including_cargo_edit_and_delete(self):
        self.client.force_login(self.manager)
        cargo = Cargo.objects.create(
            reference='CR-2026-77', expedition=self.expedition, description='Fuel',
            origin='McMurdo', destination='Dome C', weight_kg=25, sender_name='Depot',
        )
        for url in [
            reverse('expedition:expedition_list'),
            reverse('expedition:expedition_create'),
            reverse('expedition:asset_list'),
            reverse('expedition:asset_create'),
            reverse('expedition:cargo_list'),
            reverse('expedition:cargo_create'),
            reverse('expedition:cargo_update', args=[cargo.pk]),
            reverse('expedition:personnel_list'),
            reverse('expedition:basecamp_list'),
            reverse('expedition:search'),
            reverse('expedition:dashboard'),
        ]:
            self.assertEqual(self.client.get(url).status_code, 200, f'Expected 200 for {url}')
        delete_resp = self.client.post(reverse('expedition:cargo_delete', args=[cargo.pk]))
        self.assertEqual(delete_resp.status_code, 302)
        self.assertFalse(Cargo.objects.filter(pk=cargo.pk).exists())


class AuthAndSessionTests(BaseDataMixin, TestCase):
    def setUp(self):
        self.make_data()
        self.user = self.make_user()

    def test_operational_pages_redirect_anonymous_users_to_login(self):
        protected_urls = [
            reverse('expedition:expedition_list'),
            reverse('expedition:expedition_detail', args=[self.expedition.pk]),
            reverse('expedition:expedition_detail_regex', args=[self.expedition.pk]),
            reverse('expedition:asset_list'),
            reverse('expedition:asset_detail', args=[self.asset.pk]),
            reverse('expedition:cargo_list'),
            reverse('expedition:cargo_create'),
            reverse('expedition:personnel_list'),
            reverse('expedition:basecamp_list'),
            reverse('expedition:basecamp_detail', args=[self.camp.pk]),
            reverse('expedition:search'),
            reverse('expedition:dashboard'),
        ]
        login_url = reverse('expedition:login')
        for url in protected_urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, f'Expected redirect for {url}')
            self.assertIn(login_url, response.url)

    def test_home_hides_operational_previews_from_anonymous_users(self):
        response = self.client.get(reverse('expedition:home'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Current expeditions')
        self.assertNotContains(response, 'Ready for deployment')
        self.assertNotContains(response, reverse('expedition:personnel_list'))

    def test_login_page_does_not_expose_credentials(self):
        response = self.client.get(reverse('expedition:login'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Polar@2026')

    def test_dashboard_redirects_anonymous_users_to_login(self):
        response = self.client.get(reverse('expedition:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('expedition:login'), response.url)

    def test_login_sets_session_and_logout_clears_it(self):
        response = self.client.post(reverse('expedition:login'), {
            'username': 'manager', 'password': 'Polar@2026',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.session['display_name'], 'manager')
        self.client.get(reverse('expedition:logout'))
        self.assertNotIn('display_name', self.client.session)

    def test_remember_me_sets_browser_cookie(self):
        response = self.client.post(reverse('expedition:login'), {
            'username': 'manager', 'password': 'Polar@2026', 'remember_me': 'on',
        })
        self.assertEqual(response.cookies['polar_remember'].value, 'manager')

    def test_theme_cookie_can_be_changed(self):
        response = self.client.post(reverse('expedition:set_theme'), {'theme': 'dark'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.cookies['polar_theme'].value, 'dark')
        self.assertContains(self.client.get(reverse('expedition:home')), 'theme-dark')

    def test_register_assigns_field_crew_group(self):
        Group.objects.create(name='Field Crew')
        response = self.client.post(reverse('expedition:register'), {
            'username': 'newcomer', 'email': 'new@example.com', 'first_name': 'New',
            'last_name': 'Member', 'password1': 'Sup3rSecret!42',
            'password2': 'Sup3rSecret!42',
        })
        self.assertEqual(response.status_code, 302)
        new_user = User.objects.get(username='newcomer')
        self.assertTrue(new_user.groups.filter(name='Field Crew').exists())
