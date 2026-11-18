from django.test import SimpleTestCase, override_settings

from backstage.registry.relations import (
    RELATION_MODES,
    compile_inline_relations,
    get_singleton_parent_for_child,
    validate_relation_entry,
)


class InlineRelationsValidationTests(SimpleTestCase):
    def test_invalid_mode(self):
        errors = validate_relation_entry(
            {"parent": "PressReleasesPage", "child": "PressRelease", "mode": "invalid"},
        )
        self.assertTrue(any("Invalid mode" in e for e in errors))

    def test_requires_parent_child(self):
        errors = validate_relation_entry({"mode": "hub_tabular"})
        self.assertTrue(any("parent" in e for e in errors))

    def test_relation_modes_frozen(self):
        self.assertIn("hub_tabular", RELATION_MODES)


class CompileInlineRelationsTests(SimpleTestCase):
    def test_empty_entries(self):
        compiled = compile_inline_relations([])
        self.assertEqual(compiled.standalone_child_models, [])
        self.assertEqual(compiled.admin_overrides_patch, {})


def _singleton_inline_relations(**overrides):
    entry = {
        "parent": "tests.SingletonTestPage",
        "child": "tests.SingletonTestItem",
        "mode": "default_stacked",
        "standalone_child": True,
        "hide_parent_fk_on_child": True,
    }
    entry.update(overrides)
    return [entry]


@override_settings(
    BACKSTAGE={
        "INLINE_RELATIONS": [
            {
                "parent": "tests.SingletonTestPage",
                "child": "tests.SingletonTestItem",
                "mode": "default_stacked",
                "standalone_child": True,
                "hide_parent_fk_on_child": True,
            }
        ]
    }
)
class GetSingletonParentForChildTests(SimpleTestCase):
    def test_resolves_test_child(self):
        from tests.models import SingletonTestItem, SingletonTestPage

        resolved = get_singleton_parent_for_child(SingletonTestItem)
        self.assertIsNotNone(resolved)
        assert resolved is not None
        self.assertIs(resolved[0], SingletonTestPage)
        self.assertEqual(resolved[1], "page")

    def test_returns_none_for_parent_itself(self):
        from tests.models import SingletonTestPage

        self.assertIsNone(get_singleton_parent_for_child(SingletonTestPage))

    def test_returns_none_for_unrelated_model(self):
        from tests.models import NavSampleArticle

        self.assertIsNone(get_singleton_parent_for_child(NavSampleArticle))

    def test_returns_none_when_hide_flag_falsy(self):
        from tests.models import SingletonTestItem

        with override_settings(BACKSTAGE={"INLINE_RELATIONS": _singleton_inline_relations(hide_parent_fk_on_child=False)}):
            self.assertIsNone(get_singleton_parent_for_child(SingletonTestItem))

    def test_returns_none_for_non_singleton_parent(self):
        from tests.models import SingletonTestItem

        with override_settings(
            BACKSTAGE={
                "INLINE_RELATIONS": _singleton_inline_relations(parent="tests.NavSampleArticle"),
            }
        ):
            self.assertIsNone(get_singleton_parent_for_child(SingletonTestItem))
