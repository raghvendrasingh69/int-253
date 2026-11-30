"""
Unit V / VI helper: create demo records, groups, users and permissions.

Run with:  python manage.py seed_demo_data
The command is idempotent, so it is safe to run more than once.
"""

from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, Permission, User
from django.core.management.base import BaseCommand
from django.utils import timezone

from expedition.models import Asset, AssetCategory, BaseCamp, Cargo, Expedition, Personnel, Service


class Command(BaseCommand):
    help = 'Load polar logistics demo data (bases, services, assets, users and groups).'

    def handle(self, *args, **options):
        self.create_users_and_groups()
        camps = self.create_base_camps()
        self.create_services()
        categories = self.create_categories()
        expeditions = self.create_expeditions(camps)
        self.create_assets(categories, camps, expeditions)
        self.create_cargo(expeditions)
        self.create_personnel(camps, expeditions)
        self.stdout.write(self.style.SUCCESS('Demo data is ready.'))

    def create_users_and_groups(self):
        permissions = Permission.objects.filter(
            content_type__app_label='expedition'
        )
        groups = {
            'Dispatchers': ['add_cargo', 'change_cargo', 'view_cargo',
                            'view_expedition', 'view_asset'],
            'Logistics Managers': [p.codename for p in permissions],
            'Field Crew': ['view_expedition', 'view_asset', 'view_cargo', 'view_basecamp'],
        }
        for name, codenames in groups.items():
            group, _ = Group.objects.get_or_create(name=name)
            group.permissions.set(Permission.objects.filter(codename__in=codenames))

        accounts = [
            ('admin', 'Admin', 'NORTHSTAR', True, 'Logistics Managers'),
            ('dispatcher', 'Asha', 'Rao', False, 'Dispatchers'),
            ('manager', 'Erik', 'Larsen', False, 'Logistics Managers'),
            ('crew', 'Mina', 'Okafor', False, 'Field Crew'),
        ]
        for username, first, last, is_superuser, group_name in accounts:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={'first_name': first, 'last_name': last,
                          'email': f'{username}@northstar.example',
                          'is_staff': is_superuser, 'is_superuser': is_superuser},
            )
            if created:
                user.set_password('Polar@2026')
                user.save()
            user.groups.add(Group.objects.get(name=group_name))
        self.stdout.write('  users and groups: ok')

    def create_base_camps(self):
        data = [
            ('McMurdo Station', 'MCM', 'Ross Island, Antarctica', -77.84632, 166.67605, 'ACTIVE'),
            ('Amundsen-Scott', 'AMS', 'South Pole, Antarctica', -90.00000, 0.0, 'ACTIVE'),
            ('Dome C', 'DOM', 'East Antarctic Plateau', -75.11667, 123.35000, 'WINTERIZED'),
            ('Ny-Alesund', 'NYA', 'Svalbard, Arctic', 78.92333, 11.92222, 'ACTIVE'),
            ('CFS Alert', 'ALR', 'Ellesmere Island, Canada', 82.50139, -62.33861, 'PLANNED'),
        ]
        camps = {}
        for name, code, region, lat, lon, status in data:
            camp, _ = BaseCamp.objects.get_or_create(
                code=code,
                defaults={'name': name, 'region': region, 'latitude': lat,
                          'longitude': lon, 'status': status,
                          'established_on': date(1956, 1, 1)},
            )
            camps[code] = camp
        self.stdout.write('  base camps: ok')
        return camps

    def create_services(self):
        data = [
            ('Ice Road Transport', 'ice-road', 'route',
             'Tracked convoys that move cargo over sea ice and glacier routes.',
             'Planned routes, weather windows and escort vehicles for every delivery.'),
            ('Cold-chain Storage', 'cold-chain', 'snow',
             'Powered containers and insulated depots for sensitive supplies.',
             'Temperature monitored 24/7 with backup generators at each depot.'),
            ('Aerial Resupply', 'aerial-resupply', 'plane',
             'Ski-equipped aircraft for remote and time-critical drop zones.',
             'Runway surveys, load planning and airborne delivery coordination.'),
            ('Depot & Warehousing', 'depot-warehousing', 'warehouse',
             'Secure staging yards and asset parking at every active base.',
             'Barcode tagging, inventory counts and scheduled maintenance bays.'),
            ('Field Engineering', 'field-engineering', 'compass',
             'Technicians who keep vehicles, radios and shelters operational.',
             'Rapid repair crews with spare-part kits tuned to polar conditions.'),
            ('Safety & Compliance', 'safety-compliance', 'shield',
             'Risk assessments, training and incident reporting for every mission.',
             'Certified guides and checklists that meet polar operating standards.'),
        ]
        for name, slug, icon, tagline, description in data:
            Service.objects.get_or_create(
                slug=slug,
                defaults={'name': name, 'icon': icon, 'tagline': tagline,
                          'description': description, 'is_featured': True},
            )
        self.stdout.write('  services: ok')

    def create_categories(self):
        result = {}
        for name, description in [
            ('Vehicles', 'Tracked and wheeled transport'),
            ('Shelter', 'Tents and habitable modules'),
            ('Communications', 'Radio and satellite equipment'),
            ('Power', 'Generators and energy storage'),
            ('Safety', 'Rescue and survival equipment'),
        ]:
            slug = name.lower()
            category, _ = AssetCategory.objects.get_or_create(
                slug=slug, defaults={'name': name, 'description': description}
            )
            result[slug] = category
        self.stdout.write('  asset categories: ok')
        return result

    def create_expeditions(self, camps):
        today = date.today()
        data = [
            ('Aurora Ice Core', 'POL-2401', 'Dome C', camps['DOM'],
             today - timedelta(days=40), today + timedelta(days=20), 'ACTIVE'),
            ('Trans-Antarctic Traverse', 'POL-2402', 'Amundsen-Scott', camps['AMS'],
             today + timedelta(days=30), today + timedelta(days=95), 'PLANNING'),
            ('Svalbard Glacier Survey', 'POL-2311', 'Ny-Alesund', camps['NYA'],
             today - timedelta(days=150), today - timedelta(days=110), 'COMPLETED'),
            ('Ross Sea Resupply', 'POL-2403', 'McMurdo Station', camps['MCM'],
             today - timedelta(days=12), today + timedelta(days=45), 'ACTIVE'),
            ('Ellesmere Recon', 'POL-2404', 'CFS Alert', camps['ALR'],
             today + timedelta(days=120), today + timedelta(days=160), 'ON_HOLD'),
        ]
        result = {}
        for name, code, destination, camp, start, end, status in data:
            expedition, _ = Expedition.objects.get_or_create(
                code=code,
                defaults={'name': name, 'destination': destination, 'base_camp': camp,
                          'start_date': start, 'end_date': end, 'status': status,
                          'leader': User.objects.get(username='manager') if code == 'POL-2401' else None,
                          'description': 'Integrated logistics and asset support mission.'},
            )
            result[code] = expedition
        self.stdout.write('  expeditions: ok')
        return result

    def create_assets(self, categories, camps, expeditions):
        data = [
            ('PX-1001', 'Tracked cargo hauler H1', 'vehicles', 'MCM', 'POL-2404', 'IN_USE'),
            ('PX-1002', 'Tracked cargo hauler H2', 'vehicles', 'MCM', None, 'READY'),
            ('PX-1003', 'Snow cat SC-7', 'vehicles', 'DOM', 'POL-2401', 'IN_USE'),
            ('PX-2001', 'Polar habitat module A', 'shelter', 'AMS', 'POL-2402', 'READY'),
            ('PX-2002', 'Field tent kit (4 berth)', 'shelter', 'NYA', 'POL-2311', 'MAINTENANCE'),
            ('PX-3001', 'Iridium satellite terminal', 'communications', 'MCM', 'POL-2404', 'IN_USE'),
            ('PX-3002', 'HF radio set', 'communications', 'NYA', None, 'READY'),
            ('PX-4001', 'Diesel generator 60 kW', 'power', 'AMS', 'POL-2402', 'READY'),
            ('PX-4002', 'Solar array kit', 'power', 'DOM', 'POL-2401', 'IN_USE'),
            ('PX-5001', 'Crevasse rescue kit', 'safety', 'MCM', None, 'READY'),
            ('PX-5002', 'Medical telemetry unit', 'safety', 'ALR', None, 'RETIRED'),
            ('PX-5003', 'Cold-weather suit set', 'safety', 'NYA', 'POL-2311', 'READY'),
        ]
        for index, (tag, name, category, camp, expedition, status) in enumerate(data):
            Asset.objects.get_or_create(
                tag=tag,
                defaults={
                    'name': name, 'category': categories[category], 'base_camp': camps[camp],
                    'expedition': expeditions.get(expedition), 'status': status,
                    'condition': Asset.CONDITION_GOOD if index % 4 else Asset.CONDITION_EXCELLENT,
                    'purchase_date': date(2022 + index % 4, 3, 15),
                    'value_usd': Decimal(12000 + index * 1750),
                    'notes': 'Inspected before deployment.',
                    'assigned_to': User.objects.get(username='crew') if index % 3 == 0 else None,
                },
            )
        self.stdout.write('  assets: ok')

    def create_cargo(self, expeditions):
        data = [
            ('CR-2401-01', 'POL-2401', 'Fuel drums (24)', 'McMurdo', 'Dome C', Decimal('4800.00'), 'BOOKED'),
            ('CR-2401-02', 'POL-2401', 'Ice core sampling tubes', 'Dome C', 'McMurdo', Decimal('320.50'), 'IN_TRANSIT'),
            ('CR-2402-01', 'POL-2402', 'Habitat spare parts', 'McMurdo', 'South Pole', Decimal('2100.00'), 'BOOKED'),
            ('CR-2311-01', 'POL-2311', 'Survey instruments', 'Ny-Alesund', 'Oslo', Decimal('760.00'), 'DELIVERED'),
            ('CR-2403-01', 'POL-2403', 'Fresh provisions', 'Christchurch', 'McMurdo', Decimal('5400.00'), 'IN_TRANSIT'),
            ('CR-2403-02', 'POL-2403', 'Radio spare kit', 'McMurdo', 'Ross Sea', Decimal('115.00'), 'DELAYED'),
            ('CR-2404-01', 'POL-2404', 'Recon drone parts', 'Alert', 'Resolute', Decimal('240.00'), 'BOOKED'),
        ]
        for reference, code, description, origin, destination, weight, status in data:
            Cargo.objects.get_or_create(
                reference=reference,
                defaults={'expedition': expeditions[code], 'description': description,
                          'origin': origin, 'destination': destination, 'weight_kg': weight,
                          'sender_name': 'NORTHSTAR Depot', 'status': status,
                          'eta': (timezone.now().date() + timedelta(days=7))},
            )
        self.stdout.write('  cargo: ok')

    def create_personnel(self, camps, expeditions):
        data = [
            ('Erik Larsen', 'LEADER', 'POL-2401', 'MCM'),
            ('Mina Okafor', 'LOGISTICS', 'POL-2401', 'MCM'),
            ('Tomas Berg', 'ENGINEER', 'POL-2401', 'DOM'),
            ('Priya Nair', 'MEDIC', 'POL-2403', 'MCM'),
            ('Jonas Vik', 'GUIDE', 'POL-2311', 'NYA'),
            ('Asha Rao', 'LOGISTICS', 'POL-2404', 'MCM'),
            ('Lena Fischer', 'ENGINEER', 'POL-2402', 'AMS'),
            ('Omar Haddad', 'GUIDE', 'POL-2402', 'ALR'),
            ('Sofia Ricci', 'MEDIC', 'POL-2311', 'NYA'),
            ('Kwame Mensah', 'LEADER', 'POL-2404', 'ALR'),
        ]
        for full_name, role, code, camp in data:
            user = User.objects.filter(
                first_name=full_name.split()[0],
                last_name=full_name.split()[-1],
            ).first()
            Personnel.objects.get_or_create(
                full_name=full_name,
                defaults={'role': role, 'expedition': expeditions[code],
                          'base_camp': camps[camp], 'email': 'crew@northstar.example',
                          'phone': '+47 900 12 345', 'joined_on': date(2024, 1, 15),
                          'user': user},
            )
        self.stdout.write('  crew: ok')
