import importlib.util
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / "scripts/check_shared_question_uncertainty.py"
SPEC = importlib.util.spec_from_file_location("shared_questions", PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class SharedQuestionTests(unittest.TestCase):
    def test_shared_rows_move_together(self):
        import numpy as np
        data = {
            "a": {"trec_coarse": np.array([1., 0.]), "trec_fine": np.array([-1., 0.])},
            "b": {"trec_coarse": np.array([0., 1.]), "trec_fine": np.array([0., -1.])},
        }
        result = MODULE.analyze(data, draws=200, seed=3)
        self.assertEqual(result["question_dataset_rows"], 4)
        self.assertEqual(result["distinct_question_hashes"], 2)
        self.assertEqual(result["effects"]["removal"]["ci95"], [0., 0.])
        self.assertEqual(result["effects"]["insertion"]["ci95"], [0., 0.])

    def test_saved_report(self):
        import subprocess, sys
        subprocess.run([sys.executable, "-B", str(PATH), "--check"], check=True, stdout=subprocess.DEVNULL)

if __name__ == "__main__":
    unittest.main()
