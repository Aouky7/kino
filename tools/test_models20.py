"""Reject missing or mistyped screen/model getter links."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))
from build20.models import getter_calls
import models_check


class ModelCaller20Tests(unittest.TestCase):
    def setUp(self):
        self.calls = [f'    invoke-virtual {{v0}}, L{models_check.PREFIX}{owner};->{method}(){result}'
                      for owner, getters in models_check.GETTERS.items() for method, result in getters]

    def body(self, calls):
        return '.method public static render()V\n    .registers 1\n' + '\n'.join(calls) + '\n    return-void\n.end method\n'

    def test_all_six_getters_can_be_split_between_screen_and_content(self):
        found = getter_calls((self.body(self.calls[:3]), self.body(self.calls[3:])))
        self.assertEqual(len(found), 6)

    def test_missing_or_changed_getter_descriptor_fails(self):
        for calls in (self.calls[:-1], [line.replace('getId()', 'getOtherId()') for line in self.calls],
                      [line.replace('getPlugins()Ljava/util/List;', 'getPlugins()Ljava/util/Set;')
                       for line in self.calls]):
            with self.subTest(calls=calls), self.assertRaisesRegex(ValueError, 'getter ABI differs'):
                getter_calls((self.body(calls),))

    def test_new_screen_retires_old_model_calls_explicitly(self):
        self.assertEqual(getter_calls((self.body([]),), expected=()), [])
        with self.assertRaisesRegex(ValueError, 'getter ABI differs'):
            getter_calls((self.body(self.calls[:1]),), expected=())


if __name__ == '__main__':
    unittest.main()
