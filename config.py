"""Edit settings here, then restart kernels before running the notebooks."""
from pathlib import Path
import os
ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
OUT = ROOT / 'outputs'
OUT.mkdir(exist_ok=True)
SEED = 42
# Start with fast mode to test the complete workflow. Switch to research mode and rerun all stages.
MODE = os.getenv('PAMPA_MODE', 'research')  # 'fast' or 'research'
RUN = Path(os.environ['PAMPA_RUN_DIR']) if 'PAMPA_RUN_DIR' in os.environ else OUT / MODE
RUN.mkdir(exist_ok=True)
N_JOBS = 2
USE_MORDRED = os.getenv('PAMPA_MORDRED', '1') == '1'  # False is an explicitly reduced RDKit-only experiment, not a reproduction.
EXTERNAL_LABEL_ENCODING = 'unconfirmed'  # legacy TDC setting; unused by PubChem Stage 09
EXTERNAL_LABEL_EVIDENCE = ''  # legacy setting; PubChem evidence is generated in Stage 01
ALPHA = 0.10
OUTER_FOLDS = 3 if MODE == 'fast' else 5
INNER_FOLDS = 2 if MODE == 'fast' else 3
N_TRIALS = 3 if MODE == 'fast' else 20
BORUTA_ITER = 15 if MODE == 'fast' else 100
FP_BITS = 2048
# Optional: set to True to generate 3D descriptors in Stage 02, then rerun subsequent stages.
USE_3D = os.getenv('PAMPA_3D', '0') == '1'
# Optional validated pH data: data/ph74_properties.csv with columns InChIKey, pKa, LogD74, ...
USE_PH = os.getenv('PAMPA_PH', '0') == '1'
