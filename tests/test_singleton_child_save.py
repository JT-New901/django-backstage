from __future__ import annotations

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase, override_settings

from backstage.registry.factory import build_admin_class
from tests.models import SingletonTestItem, SingletonTestPage

INLINE_RELATIONS = [
    {
        "parent": "tests.SingletonTestPage",
        "child": "tests.SingletonTestItem",
        "mode": "default_stacked",
        "standalone_child": True,
        "hide_parent_fk_on_child": True,
    }
]


@override_settings(BACKSTAGE={"INLINE_RELATIONS": INLINE_RELATIONS})
class SingletonChildSaveModelTests(TestCase):
    def setUp(self) -> None:
        self.factory = RequestFactory()
        User = get_user_model()
        self.staff = User.objects.create_user(username="staff-singleton", password="pass", is_staff=True)
        self.request = self.factory.post("/admin/tests/singletontestitem/add/")
        self.request.user = self.staff

    def _admin_for(self, model):
        from django.contrib import admin

        return build_admin_class(model)(model, admin.site)

    def test_standalone_add_auto_assigns_singleton_page(self) -> None:
        SingletonTestPage.objects.all().delete()
        model_admin = self._admin_for(SingletonTestItem)
        obj = SingletonTestItem(title="Auto parent assignment")
        self.assertIsNone(obj.page_id)
        model_admin.save_model(self.request, obj, form=None, change=False)
        self.assertIsNotNone(obj.pk)
        self.assertEqual(obj.page_id, 1)
        self.assertTrue(SingletonTestPage.objects.filter(pk=1).exists())

    def test_explicit_parent_fk_is_preserved(self) -> None:
        parent, _ = SingletonTestPage.objects.get_or_create(pk=1)
        model_admin = self._admin_for(SingletonTestItem)
        obj = SingletonTestItem(title="Explicit parent kept", page=parent)
        model_admin.save_model(self.request, obj, form=None, change=False)
        self.assertEqual(obj.page_id, parent.pk)
