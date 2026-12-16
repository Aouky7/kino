"""Independent expectation and exact class-origin negative controls."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))
from build20.screen import TARGETS, require_origins, validate_cases


class Screen20Tests(unittest.TestCase):
    def test_independent_expectations_reject_equal_but_wrong_observations(self):
        valid = [dict(name='branch', actual={'value': 1}, expected={'value': 1})]
        self.assertEqual(validate_cases(valid), 1)
        for invalid in ([], valid * 2, [dict(name='branch', actual={'value': 2}, expected={'value': 1})],
                        [dict(name='branch', actual={}, expected={'value': 1})]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_cases(invalid)

    def test_every_complete_target_has_the_actual_jar_origin(self):
        actual = Path('/tmp/rev-kore-screen20-test/actual.jar')
        rows = [dict(**{'class': name}, origin=str(actual)) for name in TARGETS]
        require_origins(rows, actual)
        for invalid in (rows[:-1], rows + rows[:1], [dict(row, origin='/tmp/boundary.jar') for row in rows]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                require_origins(invalid, actual)


if __name__ == '__main__':
    unittest.main()
