"""
Sube (o actualiza) la app WARAY con el modelo final a un Space de Hugging Face (SDK Docker).

    1) Una sola vez, en esta computadora:   .venv\\Scripts\\hf.exe auth login      (pega un token con permiso "Write")
    2) .venv\\Scripts\\python.exe subir_huggingface.py <usuario>/<space>            p. ej.  kiara/waray

Sube solo lo que necesita el Dockerfile: Dockerfile, requirements-servidor.txt, app/ y models/final/ (~320 MB).
No sube claves (app/.env), bases de datos, fotos de ofertas ni el caché del GFS.
Incluye app/datos/pronostico_vivo.npz si existe: así la primera visita no espera al modelo (el Space lo renueva solo cada hora).
La clave de Kusi (ANTHROPIC_API_KEY) va como secreto en Settings del Space, no en los archivos.
El Space se reconstruye solo al recibir los archivos (~5-10 min); queda en https://<usuario>-<space>.hf.space
"""
import sys
from pathlib import Path

from huggingface_hub import HfApi

RAIZ = Path(__file__).resolve().parent
if len(sys.argv) < 2 or '/' not in sys.argv[1]:
    sys.exit(__doc__)
repo = sys.argv[1]
api = HfApi()
print('cuenta:', api.whoami()['name'], '→ Space', repo)
api.create_repo(repo, repo_type='space', space_sdk='docker', exist_ok=True)

ignorar = ['**/__pycache__/**', '**/*.pyc', 'app/.env', 'app/datos/*.db', 'app/datos/fotos/**', 'app/datos/historico/**',
           'app/gfs_cache.npz', 'app/salidas/**', '**/*.tmp.npz']
api.upload_folder(repo_id=repo, repo_type='space', folder_path=RAIZ,
                  allow_patterns=['Dockerfile', 'requirements-servidor.txt', 'app/**', 'models/final/**'],
                  ignore_patterns=ignorar,
                  commit_message='WARAY con el modelo final (18 U-Net + LightGBM v3/v4, público 0.50272)')
print(f'listo: https://huggingface.co/spaces/{repo}  (se está reconstruyendo; la app quedará en '
      f'https://{repo.replace("/", "-").lower()}.hf.space)')
