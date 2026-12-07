import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'principles_lessons'))
import ci_shards  # noqa: E402


class PrinciplesShardPlanTest(unittest.TestCase):
    def test_real_lesson_list_is_covered_exactly_once_within_budget(self):
        keys = ci_shards.lessons()
        timings = ci_shards.load_timings()
        shards = ci_shards.plan(keys, timings)
        flat = [key for shard in shards for key in shard]
        self.assertEqual(ci_shards.coverage_problems(keys, flat), [])
        self.assertEqual(sorted(flat), sorted(keys))
        self.assertEqual(sum(len(shard) for shard in shards), len(keys))
        for shard in shards:
            load = sum(timings.get(key, ci_shards.DEFAULT_SECONDS) for key in shard)
            self.assertLessEqual(load, ci_shards.SHARD_BUDGET_SECONDS)

    def test_every_planned_lesson_has_a_case_file(self):
        for key in ci_shards.lessons():
            self.assertTrue((ci_shards.CASES / f'{key}.json').is_file(), key)

    def test_new_unmeasured_lessons_are_placed_automatically(self):
        keys = ci_shards.lessons() + [f'future-lesson-{n}' for n in range(20)]
        shards = ci_shards.plan(keys, ci_shards.load_timings())
        flat = [key for shard in shards for key in shard]
        self.assertEqual(ci_shards.coverage_problems(keys, flat), [])
        self.assertGreater(len(shards), len(ci_shards.plan(ci_shards.lessons(), ci_shards.load_timings())))

    def test_shard_count_grows_until_every_shard_fits(self):
        shards = ci_shards.plan(['a', 'b', 'c', 'd'], {'a': 60, 'b': 60, 'c': 60, 'd': 60}, budget=100)
        self.assertEqual(len(shards), 4)
        shards = ci_shards.plan(['a', 'b', 'c'], {'a': 90, 'b': 50, 'c': 50}, budget=100)
        self.assertEqual(sorted(map(sorted, shards)), [['a'], ['b', 'c']])

    def test_plan_is_deterministic_and_keeps_catalog_order_inside_a_shard(self):
        keys = ['x', 'y', 'z', 'w']
        timings = {'x': 10, 'y': 40, 'z': 30, 'w': 20}
        first = ci_shards.plan(keys, timings, budget=50)
        self.assertEqual(first, ci_shards.plan(keys, timings, budget=50))
        for shard in first:
            self.assertEqual(shard, [key for key in keys if key in shard])

    def test_duplicates_and_oversized_lessons_are_rejected(self):
        with self.assertRaises(ValueError):
            ci_shards.plan(['a', 'a'], {})
        with self.assertRaises(ValueError):
            ci_shards.plan(['a'], {'a': ci_shards.MAX_LESSON_SECONDS + 1})

    def test_coverage_reports_missing_duplicate_and_unknown(self):
        problems = ci_shards.coverage_problems(['a', 'b', 'c'], ['a', 'a', 'c', 'z'])
        self.assertIn('missing: b', problems)
        self.assertIn('ran 2 times: a', problems)
        self.assertIn('not in the lesson list: z', problems)


if __name__ == '__main__':
    unittest.main()
