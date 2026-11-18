from __future__ import annotations

from typing import Any

from django.db import models, transaction
from django.http import HttpRequest

from backstage.admin import ModelAdmin
from backstage.branding import resolve_site_url
from backstage.contrib.inlines.admin import StackedInline, TabularInline
from backstage.contrib.inlines.hub import HubInlineMixin
from backstage.mixins.rich_text import RichTextAdminMixin, RichTextInlineMixin
from backstage.preview.routes import resolve_preview_route
from backstage.preview.service import PreviewTokenService
from backstage.registry.editor_meta import EditorMetadataMixin


class BackstageModelAdmin(EditorMetadataMixin, RichTextAdminMixin, ModelAdmin):
    show_full_result_count = False
    preview_enabled = False
    preview_split_pane = True
    changelist_row_edit = True
    changelist_row_delete = True
    changelist_editable_ux = True

    def _ensure_hidden_singleton_parent(self, obj: models.Model) -> None:
        """Auto-assign the hidden singleton parent for standalone child adds.

        Respects ``hide_parent_fk_on_child`` INLINE_RELATIONS: when the child
        form excludes the parent FK, a standalone Add would otherwise save
        ``<fk>_id=None`` and raise ``IntegrityError``. Never overwrites an
        explicitly set FK (e.g. inline saves).
        """
        from backstage.registry.relations import get_singleton_parent_for_child

        resolved = get_singleton_parent_for_child(self.model)
        if resolved is None:
            return
        parent_model, fk_name = resolved
        try:
            fk_field = self.model._meta.get_field(fk_name)
            attname = fk_field.get_attname()
        except Exception:
            attname = f"{fk_name}_id"
        if getattr(obj, attname, None) is not None:
            return
        with transaction.atomic():
            parent, _ = parent_model._default_manager.get_or_create(pk=1)
            setattr(obj, fk_name, parent)

    def save_model(self, request: HttpRequest, obj: models.Model, form: Any, change: Any) -> None:
        self._ensure_hidden_singleton_parent(obj)
        super().save_model(request, obj, form, change)

    def preview_route(self, obj) -> str | None:
        return resolve_preview_route(obj)

    def get_preview_url(self, request, obj) -> str | None:
        route = self.preview_route(obj)
        if not route:
            return None
        token = PreviewTokenService().generate(request.user.pk, obj)
        frontend_url = resolve_site_url()
        return f"{frontend_url}{route}?preview={token}"

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        obj = self.get_object(request, object_id)
        if self.preview_enabled and self.preview_split_pane and obj and request.user.is_staff:
            extra_context["preview_url"] = self.get_preview_url(request, obj)
            extra_context["preview_split_pane"] = True
        return super().change_view(request, object_id, form_url, extra_context=extra_context)


class BackstageTabularInline(EditorMetadataMixin, RichTextInlineMixin, TabularInline):
    pass


class BackstageStackedInline(EditorMetadataMixin, RichTextInlineMixin, StackedInline):
    collapsible = True


class BackstageHubTabularInline(HubInlineMixin, BackstageTabularInline):
    hub_show_title = False
    show_title = False


class BackstageHubStackedInline(HubInlineMixin, BackstageStackedInline):
    hub_show_title = True
    show_title = True
    collapsible = True


class SingletonAdmin(BackstageModelAdmin):
    def has_delete_permission(self, request, obj=None):
        return False

    def _ensure_singleton(self):
        return self.model.objects.get_or_create(pk=1)[0]

    def has_add_permission(self, request):
        if hasattr(self.model, "_default_manager"):
            return not self.model._default_manager.exists()
        return True

    def changelist_view(self, request, extra_context=None):
        from django.shortcuts import redirect

        obj = self._ensure_singleton()
        return redirect(f"{obj.pk}/change/")

    def change_view(self, request, object_id, form_url="", extra_context=None):
        if str(object_id) == "1":
            self._ensure_singleton()
        return super().change_view(request, object_id, form_url, extra_context=extra_context)
