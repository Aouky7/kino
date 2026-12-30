"""Source guards for destructive Compose callbacks; not a substitute for device UI tests."""
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCREEN = ROOT / "app-mobile/src/main/java/com/github/tvbox/osc/mobile/ui/settings/ApiConfigScreen.kt"


class SourceDeleteConfirmationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SCREEN.read_text(encoding="utf-8")
        cls.bulk = cls.source.split("deletingCustomSources?.let { records ->", 1)[1].split(
            "deleting?.let { line ->", 1,
        )[0]
        cls.single = cls.source.split("deleting?.let { record ->", 1)[1].split(
            "/** 自定义站源列表中的单条卡片。 */", 1,
        )[0]

    def test_aggregate_menu_only_stages_a_nonempty_confirmation(self):
        entry = self.source.split("onDelete = {", 1)[1].split("onNodeCacheSettings", 1)[0]
        self.assertIn("if (records.isNotEmpty())", entry)
        self.assertIn("deletingCustomSources = records", entry)
        self.assertNotIn("vm.removeCustomSources", entry)
        self.assertNotIn("onApplied()", entry)

    def test_bulk_delete_can_only_run_after_confirming_the_current_snapshot(self):
        self.assertEqual(1, self.source.count("vm.removeCustomSources("))
        confirm = self.bulk.split("confirmButton = {", 1)[1].split("dismissButton = {", 1)[0]
        self.assertIn("takeIf { it == records }", confirm)
        self.assertIn("if (current.isEmpty())", confirm)
        self.assertIn("else if (current != pending)", confirm)
        action = confirm.split("} else {", 1)[1]
        self.assertLess(action.index("deletingCustomSources = null"), action.index("vm.removeCustomSources("))

    def test_single_delete_clears_the_pending_record_before_async_work(self):
        confirm = self.single.split("confirmButton = {", 1)[1].split("dismissButton =", 1)[0]
        self.assertIn("val target = deleting ?: return@TextButton", confirm)
        self.assertLess(confirm.index("deleting = null"), confirm.index("onDelete(target)"))

    def test_dismiss_and_cancel_only_clear_pending_state(self):
        for dialog, state in ((self.bulk, "deletingCustomSources"), (self.single, "deleting")):
            self.assertIn(f"onDismissRequest = {{ {state} = null }}", dialog)
            self.assertIn(f'TextButton(onClick = {{ {state} = null }}) {{ Text("取消") }}', dialog)

    def test_warnings_explain_irreversible_directory_cleanup(self):
        for dialog in (self.bulk, self.single):
            self.assertIn("此操作不可撤销", dialog)
            self.assertIn("全部内容", dialog)
            self.assertIn("聚合接口", dialog)
            self.assertIn("heightIn(max = 360.dp).verticalScroll", dialog)
        self.assertIn("${records.size}", self.bulk)
        self.assertIn("records.joinToString", self.bulk)
        self.assertIn("${record.name.ifBlank", self.single)


if __name__ == "__main__":
    unittest.main()
