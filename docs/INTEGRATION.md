# Backstage integration (human path)

Single onboarding guide for developers. For exhaustive reference, see [README.md](README.md).

## 1. Install the package

```text
uv add "django-backstage[tinymce] @ git+https://github.com/JatraTech/django-backstage.git"
```

Source: [github.com/JatraTech/django-backstage](https://github.com/JatraTech/django-backstage). After upgrades, run `python manage.py migrate backstage`.

In `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    "backstage",
    "backstage.contrib.forms",
    "backstage.contrib.inlines",
    "django.contrib.admin",  # after backstage
    # your apps
]
```

URLs:

```python
path("backstage/", include("backstage.urls")),
path("admin/", admin.site.urls),
```

```bash
python manage.py migrate backstage
```

Apply migrations after upgrading the package (includes `0002_backfill_branding_from_config` for existing Admin appearance rows, `0003_backstagesettings_favicon_light` for tab icons, and **`0004_adminlogentrymeta` / `0005_adminactivitylog`** for admin activity IP metadata and the Admin activity proxy). New or replaced logos generate `favicon_light` automatically when Admin appearance is saved.

Details: [guides/QUICKSTART.md](guides/QUICKSTART.md).

## 2. Host config (one file)

Copy the template:

```bash
cp docs/examples/backstage_host.example.py yourapp/backstage_host.py
```

Customize navigation, overrides, editor meta, and **`resolve_preview_route`** in **`yourapp/backstage_host.py`**.

If `settings.py` imports from `backstage_host` at module level, **import Django models inside `resolve_preview_route`**, not at the top of `backstage_host.py`.

Wire `settings.py`:

```python
from yourapp.backstage_host import (
    ADMIN_OVERRIDES,
    FIELD_EDITOR_META,
    MODEL_ICONS,
    MODEL_LABELS,
    NAV_GROUPS,
    TAB_DESCRIPTIONS,
)

BACKSTAGE = {
    "SITE_TITLE": "Acme Admin",
    "SITE_HEADER": "Acme Corp",
    "SITE_URL": FRONTEND_URL,
    "NAV_GROUPS": NAV_GROUPS,
    "MODEL_ICONS": MODEL_ICONS,
    "MODEL_LABELS": MODEL_LABELS,
    "PREVIEW_ROUTE_CALLBACK": "yourapp.backstage_host.resolve_preview_route",
    "ADMIN_OVERRIDES": ADMIN_OVERRIDES,
    "FIELD_EDITOR_META": FIELD_EDITOR_META,
    "TAB_DESCRIPTIONS": TAB_DESCRIPTIONS,
}
```

See [examples/settings_snippet.py](examples/settings_snippet.py).

## 3. Model conventions

Auto-admin detects `SingletonModel`, SEO field names, and rich-text field names. Copy abstract bases from [examples/host_singleton.py](examples/host_singleton.py) and [examples/host_seo_mixin.py](examples/host_seo_mixin.py).

For headless/public APIs, copy [examples/host_cms_api_utils.py](examples/host_cms_api_utils.py) and [examples/host_singleton_viewset.py](examples/host_singleton_viewset.py).

Full contract: [guides/HOST_CONTRACT.md](guides/HOST_CONTRACT.md).

**Page-child models (sidebar):** If a model has a single foreign key to a parent page in the same app (ignoring audit fields like `created_by` / `updated_by`), Backstage treats it as inline-only: it is not registered as a standalone admin and does not appear in the auto-built sidebar. Edit those rows on the parent change form tabs instead. To order and allowlist sidebar items, set optional `models` on each entry in `NAV_GROUPS` (e.g. `"website.HomePage"`). That list controls **which registered models can appear** and in what order; each user only sees links their `ModelAdmin.has_view_permission` allows (custom admins included).

For extra inline classes, fieldsets, or ordering on a parent, use `ADMIN_OVERRIDES` in `backstage_host.py` (e.g. `"inlines"`, `"fieldsets"`). See [features/CUSTOMIZATION.md](features/CUSTOMIZATION.md).

### Inline relations (`INLINE_RELATIONS`)

Declare parent → child edges in `BACKSTAGE["INLINE_RELATIONS"]` (export a list from `backstage_host.py`). At startup the package compiles them into inlines, `STANDALONE_CHILD_MODELS`, and child `exclude` as needed:

| `mode` | Behavior |
|--------|----------|
| `default_stacked` | Editable stacked inline (factory default if omitted) |
| `default_tabular` | Editable tabular inline |
| `hub_tabular` / `hub_stacked` | Read-only summary + Edit/Delete + Add/View all footer |

Set **`primary_tab_slug`** on a hub entry to anchor the hub panel on a parent fieldset tab (same tab bar as `classes: ["tab"]` fieldsets). See [reference/CONFIGURATION.md](reference/CONFIGURATION.md).

Set **`hide_parent_fk_on_child`** on a standalone-child entry to hide the parent FK on the child Add form. When the parent inherits `SingletonModel`, `BackstageModelAdmin.save_model` auto-assigns `get_or_create(pk=1)` so standalone Adds never hit `<fk>_id IS NULL` `IntegrityError`; an explicitly set FK is never overwritten. Custom `save_model` overrides must call `super().save_model()` to keep the auto-fill.

### Admin activity log

The package registers **Admin activity** (read-only changelist over Django admin `LogEntry` rows) and enriches the dashboard **Recent activity** widget.

**Host steps:**

1. After upgrading `backstage/`, run `python manage.py migrate backstage` (migrations `0004`–`0005`).
2. Add middleware **after** `AuthenticationMiddleware`:

   ```python
   "backstage.middleware.AdminRequestMiddleware",
   ```

3. Optional production IP logging: set `BACKSTAGE["TRUSTED_PROXY_COUNT"]` to the number of trusted reverse proxies in front of Django (often `1` for nginx → Docker). Unset locally.
4. In `NAV_GROUPS`, allowlist **`backstage.AdminActivityLog`** under System (with Users, Groups, Admin appearance). Set `MODEL_ICONS` / `MODEL_LABELS` for `adminactivitylog` if desired.
5. In `DASHBOARD.recent_activity`, set `full_list_url_name` to `"admin:backstage_adminactivitylog_changelist"` (default in package `CONFIG_DEFAULTS`).

**Behavior:** Staff see their own actions; superusers see all. Historical rows keep change text; IP appears only for edits after deploy. Object history shows IP when metadata exists.

## 4. Editor copy policy

| Put copy on… | When |
|--------------|------|
| **Model** | Default labels and help (SEO, limits) |
| **`FIELD_EDITOR_META` in `backstage_host.py`** | Jargon, inlines, rich-text hints |
| **`TAB_DESCRIPTIONS`** | Tab intro paragraphs |

Do not duplicate the same text on model and meta.

## 5. Customize admin

1. `ADMIN_OVERRIDES` in `backstage_host.py`
2. Editor meta / tab descriptions in the same file
3. Unregister + custom `ModelAdmin` only when needed — [features/CUSTOMIZATION.md](features/CUSTOMIZATION.md). Copy [examples/host_admin_utils.example.py](examples/host_admin_utils.example.py) into your project for `replace_admin`, hub inline helpers, and `apply_host_overrides`.

## 6. Preview (optional)

Implement `resolve_preview_route` in **`backstage_host.py`**. The SPA sends preview tokens on API requests; add **`x-preview-token`** to `CORS_ALLOW_HEADERS` in your `settings.py` (see [features/PREVIEW_AND_FRONTEND.md](features/PREVIEW_AND_FRONTEND.md) and [examples/settings_snippet.py](examples/settings_snippet.py)).

## Verify in your project

```bash
python manage.py check_backstage_integration
```

The integration check prints **warnings** when `FIELD_EDITOR_META` repeats a model field’s `verbose_name` or `help_text` — remove those entries from host meta. It also validates `DRAFT_PUBLISH` models have `live_version` and a preview route mapping.

Draft/publish: [features/DRAFT_PUBLISH.md](features/DRAFT_PUBLISH.md).

Branding: **System → Admin appearance**. Text fields (title, header, subheader) are stored in the DB; `BACKSTAGE` SITE_* seed new or empty rows via migration/create only — see [reference/CONFIGURATION.md](reference/CONFIGURATION.md).

## Layer boundaries

Keep host-specific code out of the package when possible:

| Layer | Package | Host |
|-------|---------|------|
| Config | `BACKSTAGE` defaults, merge in `get_config()` | `backstage_host.py`, `settings.BACKSTAGE` |
| Registration | `registry/autodiscover`, `factory.build_admin_class` | `ADMIN_OVERRIDES`, unregister/custom admins |
| Domain | Draft mixin, preview callback **path**, dashboard widget builders | Models, `resolve_preview_route`, TinyMCE upload URL |
| UI | Templates, `admin-theme.css`, widgets | Optional `DASHBOARD_TEMPLATE`, `STYLES` / logos |

`backstage` must be **first** in `INSTALLED_APPS`; it installs `BackstageAdminSite` as `admin.site` during `AppConfig.ready()`.

Rich text: mixins in `backstage/mixins/rich_text.py`; upload view and `admin/tinymce_upload.js` ship in the package — see [features/EDITOR_UX.md](features/EDITOR_UX.md).

## Troubleshooting

[operations/TROUBLESHOOTING.md](operations/TROUBLESHOOTING.md)

## Optional contrib apps

The package ships optional Django apps under `backstage/contrib/`. Enable only what you need in `INSTALLED_APPS` (after `backstage`, before or with your apps):

| App | Purpose |
|-----|---------|
| `backstage.contrib.forms` | Rich text / array form widgets |
| `backstage.contrib.inlines` | Nested inline admin |
| `backstage.contrib.filters` | Advanced admin list filters |
| `backstage.contrib.simple_history` | History templates + submit line |
| `backstage.contrib.constance` | Constance config UI |
| `backstage.contrib.guardian` | Object permissions forms |
| `backstage.contrib.import_export` | Import/export preview tables |
| `backstage.contrib.waffle`, `hijack`, `location_field` | Feature flags, hijack, geo fields |

You may enable **forms** and **inlines** only; other `backstage.contrib.*` apps stay available for optional wiring and are not dead code.
