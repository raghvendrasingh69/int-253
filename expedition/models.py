"""
Unit V: Models, migrations, the ORM and foreign keys.

Each class below becomes one database table. Django creates those tables from
these Python classes with `makemigrations` and `migrate`.
"""

from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse


class BaseCamp(models.Model):
    """A permanent or seasonal polar base used by expeditions."""

    STATUS_ACTIVE = 'ACTIVE'
    STATUS_WINTERIZED = 'WINTERIZED'
    STATUS_PLANNED = 'PLANNED'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_WINTERIZED, 'Winterized'),
        (STATUS_PLANNED, 'Planned'),
    ]

    name = models.CharField(max_length=100)
    code = models.CharField(max_length=12, unique=True)
    region = models.CharField(max_length=100)
    latitude = models.DecimalField(max_digits=9, decimal_places=5)
    longitude = models.DecimalField(max_digits=9, decimal_places=5)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    established_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.code})'

    def get_absolute_url(self):
        return reverse('expedition:basecamp_detail', args=[self.pk])

    @property
    def asset_count(self):
        """Example of using a reverse FK relation from a template."""
        return self.assets.count()


class Expedition(models.Model):
    """One planned or running polar mission."""

    STATUS_PLANNING = 'PLANNING'
    STATUS_ACTIVE = 'ACTIVE'
    STATUS_COMPLETED = 'COMPLETED'
    STATUS_ON_HOLD = 'ON_HOLD'
    STATUS_CHOICES = [
        (STATUS_PLANNING, 'Planning'),
        (STATUS_ACTIVE, 'Active'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_ON_HOLD, 'On hold'),
    ]

    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20, unique=True)
    destination = models.CharField(max_length=120)
    base_camp = models.ForeignKey(
        BaseCamp, on_delete=models.PROTECT, related_name='expeditions'
    )
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_PLANNING)
    leader = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='led_expeditions',
    )
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.code} - {self.name}'

    def get_absolute_url(self):
        return reverse('expedition:expedition_detail', args=[self.pk])

    def clean(self):
        """Model level validation, also reused by the ModelForm."""
        if self.end_date and self.start_date and self.end_date < self.start_date:
            raise ValidationError({'end_date': 'End date cannot be before the start date.'})

    @property
    def duration_days(self):
        return (self.end_date - self.start_date).days + 1


class Service(models.Model):
    """The logistics services advertised on the home page."""

    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    icon = models.CharField(max_length=30, default='snow')
    tagline = models.CharField(max_length=160)
    description = models.TextField()
    is_featured = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('expedition:service_detail', args=[self.slug])


class AssetCategory(models.Model):
    """Groups equipment, e.g. vehicles, shelter, communications."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=80, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'asset categories'

    def __str__(self):
        return self.name


class Asset(models.Model):
    """A trackable piece of expedition equipment."""

    STATUS_READY = 'READY'
    STATUS_IN_USE = 'IN_USE'
    STATUS_MAINTENANCE = 'MAINTENANCE'
    STATUS_RETIRED = 'RETIRED'
    STATUS_CHOICES = [
        (STATUS_READY, 'Ready'),
        (STATUS_IN_USE, 'In use'),
        (STATUS_MAINTENANCE, 'Maintenance'),
        (STATUS_RETIRED, 'Retired'),
    ]

    CONDITION_EXCELLENT = 'EXCELLENT'
    CONDITION_GOOD = 'GOOD'
    CONDITION_FAIR = 'FAIR'
    CONDITION_POOR = 'POOR'
    CONDITION_CHOICES = [
        (CONDITION_EXCELLENT, 'Excellent'),
        (CONDITION_GOOD, 'Good'),
        (CONDITION_FAIR, 'Fair'),
        (CONDITION_POOR, 'Poor'),
    ]

    name = models.CharField(max_length=120)
    tag = models.CharField(max_length=30, unique=True)
    category = models.ForeignKey(
        AssetCategory, on_delete=models.PROTECT, related_name='assets'
    )
    base_camp = models.ForeignKey(
        BaseCamp, on_delete=models.PROTECT, related_name='assets'
    )
    expedition = models.ForeignKey(
        Expedition,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assets',
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_assets',
    )
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_READY)
    condition = models.CharField(max_length=12, choices=CONDITION_CHOICES, default=CONDITION_GOOD)
    purchase_date = models.DateField(null=True, blank=True)
    value_usd = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['tag']

    def __str__(self):
        return f'{self.tag} - {self.name}'

    def get_absolute_url(self):
        return reverse('expedition:asset_detail', args=[self.pk])

    def clean(self):
        if self.status == self.STATUS_IN_USE and self.expedition is None:
            raise ValidationError(
                {'expedition': 'An in-use asset must be assigned to an expedition.'}
            )


class Cargo(models.Model):
    """A consignment moving to or between polar bases."""

    STATUS_BOOKED = 'BOOKED'
    STATUS_IN_TRANSIT = 'IN_TRANSIT'
    STATUS_DELIVERED = 'DELIVERED'
    STATUS_DELAYED = 'DELAYED'
    STATUS_CHOICES = [
        (STATUS_BOOKED, 'Booked'),
        (STATUS_IN_TRANSIT, 'In transit'),
        (STATUS_DELIVERED, 'Delivered'),
        (STATUS_DELAYED, 'Delayed'),
    ]

    reference = models.CharField(max_length=30, unique=True)
    expedition = models.ForeignKey(
        Expedition, on_delete=models.PROTECT, related_name='cargo'
    )
    description = models.CharField(max_length=160)
    origin = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    weight_kg = models.DecimalField(max_digits=10, decimal_places=2)
    sender_name = models.CharField(max_length=100)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_BOOKED)
    eta = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.reference} - {self.description}'

    def get_absolute_url(self):
        return reverse('expedition:cargo_detail', args=[self.pk])


class Personnel(models.Model):
    """Team members assigned to missions and bases."""

    ROLE_LEADER = 'LEADER'
    ROLE_LOGISTICS = 'LOGISTICS'
    ROLE_ENGINEER = 'ENGINEER'
    ROLE_MEDIC = 'MEDIC'
    ROLE_GUIDE = 'GUIDE'
    ROLE_CHOICES = [
        (ROLE_LEADER, 'Expedition leader'),
        (ROLE_LOGISTICS, 'Logistics officer'),
        (ROLE_ENGINEER, 'Field engineer'),
        (ROLE_MEDIC, 'Medic'),
        (ROLE_GUIDE, 'Polar guide'),
    ]

    full_name = models.CharField(max_length=100)
    role = models.CharField(max_length=12, choices=ROLE_CHOICES)
    expedition = models.ForeignKey(
        Expedition,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='personnel',
    )
    base_camp = models.ForeignKey(
        BaseCamp,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='personnel',
    )
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    joined_on = models.DateField()
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='personnel_records',
    )

    class Meta:
        ordering = ['full_name']

    def __str__(self):
        return f'{self.full_name} ({self.get_role_display()})'
