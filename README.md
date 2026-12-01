# NORTHSTAR — Integrated Polar Expedition Logistics & Asset Management System

A complete Django project built **only with the topics from the syllabus (Units I–VI)**.
The visual layout follows the attached reference logistics website (sticky header,
hero, advantage cards, service grid, delivery modes, statistics band, testimonials,
field notes and footer) re-themed for polar expedition operations.

No REST framework, no JavaScript framework, no external CSS library — just Django,
Python, HTML/CSS and the Django Template Language.



----------------------------------------------------------------*-----------------

## 1. Quick start

```bash
cd polar-expedition

# optional virtual environment
python3 -m venv .venv && source .venv/bin/activate

pip install -r requirements.txt

python manage.py makemigrations          # Unit V: create migration files
python manage.py migrate                 # Unit V: apply them to the database
python manage.py seed_demo_data          # demo bases, missions, assets, users, groups
python manage.py runserver               # open http://127.0.0.1:8000/
```

Admin site: <http://127.0.0.1:8000/admin/>

| Username | Password | Role / group | What it can do |
|---|---|---|---|
| `admin` | `Polar@2026` | Superuser | Everything |
| `manager` | `Polar@2026` | Logistics Managers | Create/edit assets, expeditions, cargo |
| `dispatcher` | `Polar@2026` | Dispatchers | Add/change cargo, view records |
| `crew` | `Polar@2026` | Field Crew | View-only |

`python manage.py seed_demo_data` is safe to run repeatedly (it uses `get_or_create`).

---

## 2. Project structure (Unit I)

```
polar-expedition/
├── manage.py                       # Django-admin commands entry point
├── polar_expedition/               # the PROJECT (configuration)
│   ├── settings.py                 # apps, templates, DB, auth, sessions, logging
│   ├── urls.py                     # root URLconf + 403/404/500 handlers
│   ├── wsgi.py / asgi.py
├── expedition/                     # the APP (business domain)
│   ├── models.py                   # 7 models with ForeignKeys and validation
│   ├── admin.py                    # admin configuration + bulk actions
│   ├── forms.py                    # ModelForms, GET SearchForm, auth forms
│   ├── views.py                    # function based views (request -> response)
│   ├── urls.py                     # path() converters + one re_path() example
│   ├── context_processors.py       # site name, year, cookie theme
│   ├── tests.py                    # 34 tests covering units II–VI
│   ├── management/commands/
│   │   └── seed_demo_data.py       # custom manage.py command
│   ├── migrations/0001_initial.py
│   ├── templates/expedition/       # base.html + page templates + error pages
│   └── static/expedition/          # style.css and polar-scene.svg
└── db.sqlite3                      # created by migrate
```

---

## 3. Main URLs (Unit II)

| Path | View | Purpose |
|---|---|---|
| `/` | `home` | Landing page, ORM statistics, visit cookie + session |
| `/health/` | `health_check` | Plain-text `HttpResponse` demo |
| `/services/`, `/services/<slug>/` | service pages | URL slug parameter |
| `/expeditions/` | `expedition_list` | GET filtering with `Q` objects + pagination |
| `/expeditions/<int:pk>/` | `expedition_detail` | Path converter **and** `re_path` variant |
| `/expeditions/new/`, `.../<pk>/edit/`, `.../<pk>/delete/` | CRUD | Permission protected |
| `/assets/`, `/assets/<int:pk>/`, `/assets/new/`, ... | asset register | ModelForm validation, PRG |
| `/cargo/`, `/cargo/new/`, `/cargo/<int:pk>/` | cargo | Book and track consignments |
| `/crew/`, `/bases/`, `/bases/<int:pk>/` | people and places | Related objects via FK |
| `/search/?q=...` | `global_search` | Search four models at once |
| `/contact/` | `contact` | POST form + session flash message |
| `/dashboard/` | `dashboard` | `@login_required`, shows session/cookie data |
| `/accounts/login/`, `/logout/`, `/register/` | auth | Django login/logout and registration |
| `/accounts/theme/` | `set_theme` | POST writes a theme **cookie** |

Custom error templates: `403.html`, `404.html`, `500.html` (wired in `polar_expedition/urls.py`).

---

## 4. Syllabus coverage

| Unit | Topic | Where it is used |
|---|---|---|
| **I** | Installing Django, project/app, `manage.py` commands, structure | `manage.py`, `polar_expedition/`, `expedition/`, `requirements.txt`, `seed_demo_data` custom command |
| **II** | Views, HTTP requests/responses, URL mapping, parameters, regex URLs, error handling | `expedition/views.py`, `expedition/urls.py`, `health_check`, `handler403/404/500` |
| **III** | Templates, DTL variables, `{% for %}`, `{% if %}`, tags, inheritance, debugging, testing | `templates/expedition/base.html` + 19 child templates, `includes/_pagination.html`, `LOGGING`, `tests.py` |
| **IV** | GET/POST, forms, CSRF, POST→Redirect→GET, validation | `forms.py`, `form.html`, `contact`, `asset_create/update`, `{% csrf_token %}` on every POST |
| **V** | Models, migrations, shell CRUD, ORM, ForeignKeys, admin, groups/users/permissions, DB config | `models.py` (7 models), `migrations/`, `admin.py`, seed command (Groups + Permissions), `settings.py` `DATABASES` |
| **VI** | Cookies, sessions, users, login/logout URLs, login in views | `set_theme`, `polar_visits` / `polar_remember` cookies, `request.session` counters and flash, `login_view`, `logout_view`, `register_view` |

Templates deliberately show plain DTL features: `{{ variable }}`, `{{ value|floatformat:2 }}`,
`{{ service.description|truncatechars:110 }}`, `{% if user.is_authenticated %}`,
`{% for %}{% empty %}`, `{% url %}`, `{% static %}`, `{% csrf_token %}`, `{% include %}`,
`{% block %}` and `{% extends %}`.

---

## 5. Django shell practice (Unit V)

```bash
python manage.py shell
```

```python
from expedition.models import *
from django.contrib.auth.models import Group, User
from django.db.models import Count

# INSERT
camp = BaseCamp.objects.create(name="Test Base", code="TST", region="Arctic",
                               latitude=80.0, longitude=15.0)
cat  = AssetCategory.objects.get(slug="vehicles")
a = Asset.objects.create(name="Test sled", tag="PX-9999", category=cat,
                         base_camp=camp, status=Asset.STATUS_READY)

# SELECT / ORM filters and foreign keys
Asset.objects.filter(status="READY").select_related("base_camp")
Expedition.objects.filter(base_camp__code="MCM")
Cargo.objects.values("status").annotate(total=Count("id"))

# UPDATE
a.status = Asset.STATUS_IN_USE
a.save()
Asset.objects.filter(tag="PX-9999").update(condition="GOOD")

# DELETE
a.delete()

# Users and groups
u = User.objects.get(username="crew")
u.groups.add(Group.objects.get(name="Field Crew"))
```

---

## 6. Database configuration (Unit V)

The default is SQLite, which Python already includes:

```python
DATABASES = {
    'default': {'ENGINE': 'django.db.backends.sqlite3',
                'NAME': BASE_DIR / 'db.sqlite3'}
}
```

To use PostgreSQL, install `psycopg` and change only the `ENGINE`, `NAME`, `USER`,
`PASSWORD`, `HOST` and `PORT` values in `polar_expedition/settings.py`; the models,
views and templates stay unchanged.

---

## 7. Debugging and tests (Unit III)

```bash
python manage.py check                       # configuration check
python manage.py test expedition -v 2        # 34 automated tests
python manage.py showmigrations expedition
python manage.py sqlmigrate expedition 0001
```

`DEBUG = True` and the `LOGGING` block print request errors and important events
(e.g. asset created/deleted) in the terminal. For production set `DEBUG = False`,
replace `SECRET_KEY` and fill `ALLOWED_HOSTS`.

---

## 8. Design notes

The reference page sections map to `templates/expedition/home.html`:

| Reference section | NORTHSTAR section |
|---|---|
| Customer testimonials / hero | Hero + "Why NORTHSTAR" cards |
| Keunggulan (advantages) | On-time, visibility, integrated team cards |
| Layanan (services grid) | Six service cards from the `Service` model |
| Pengiriman darat / laut / udara | Ice-road / sea relay / aerial cards |
| 15+, 1.9k, 1k+, 4.9 statistics | Live `stats` band backed by ORM aggregates |
| Portofolio & artikel | Field notes cards from services |
| Header / footer | `base.html` navigation and footer |

All graphics are local SVG/CSS (see `static/expedition/img/polar-scene.svg`), so the
site works offline.

Colour palette applied across the header, hero, cards, buttons, highlights, tables,
forms, image artwork and hover sections:

| Colour | Use |
|---|---|
| `#A8FB98` | Headings, buttons, highlights |
| `#062B4F` | Primary background, main branding |
| `#FFFFFF` | Content sections, cards |
| `#EBEBEB` | Secondary backgrounds |
| `#E4DBD0` | Image backgrounds, vintage aesthetic |
| `#20486A` | Secondary navy, hover sections |

The cookie-driven dark variation reuses the same six colours (navy and secondary
navy swap roles, with mint text), so it never introduces a new hue.
