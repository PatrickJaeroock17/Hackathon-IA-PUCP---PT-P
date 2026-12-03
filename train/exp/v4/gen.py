"""
Genera train/exp/v4/<run>/{notebook.ipynb, kernel-metadata.json} a partir de codigo.py + configs/<run>.py.

    python train/exp/v4/gen.py <run>
"""
import json
import sys
from pathlib import Path

V4 = Path(__file__).resolve().parent
run = sys.argv[1]
cfg_src = (V4 / 'configs' / f'{run}.py').read_text(encoding='utf-8')
code = (V4 / 'codigo.py').read_text(encoding='utf-8')
common = (V4 / 'configs' / '_comun.py').read_text(encoding='utf-8')
code = code.replace('#@@CONFIG@@', f"RUN_ID = '{run}'\n" + common + '\n' + cfg_src)

out = V4 / run
out.mkdir(exist_ok=True)
nb = dict(nbformat=4, nbformat_minor=5,
          metadata=dict(kernelspec=dict(name='python3', display_name='Python 3', language='python'),
                        language_info=dict(name='python')),
          cells=[dict(cell_type='code', metadata={}, execution_count=None, outputs=[], id='c0',
                      source=code.splitlines(keepends=True))])
(out / 'notebook.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding='utf-8')
(out / 'script.py').write_text(code, encoding='utf-8')     # para pruebas locales (QUICK=1)
meta = {
    'id': f'patrickjaeroock/hiapucp-v4-{run}', 'title': f'hiapucp-v4-{run}', 'code_file': 'notebook.ipynb',
    'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': True,
    'enable_internet': False, 'machine_shape': 'NvidiaTeslaT4', 'dataset_sources': [],
    'competition_sources': ['hackathon-ia-pucp-2026'], 'kernel_sources': [], 'model_sources': [],
}
(out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
print('ok', out)
