import tempfile,unittest
from validation.literature_reference import run
class PublishedReferenceTests(unittest.TestCase):
    def test_published_group_and_coordinates(self):
        with tempfile.TemporaryDirectory() as d:
            r=run(d)
            self.assertEqual(r['group_matches'],32)
            self.assertLess(r['coordinate_cases'][0]['rmsd_reference_metric_A'],.02)
            self.assertLess(r['coordinate_cases'][1]['max_displacement_A'],1e-9)
