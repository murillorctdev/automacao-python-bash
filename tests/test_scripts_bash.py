import subprocess
import sys
from pathlib import Path

import pytest

# Os scripts Bash miram Linux (GNU tar, df -P); no Git Bash do Windows os caminhos quebram.
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="scripts Bash testados só em Linux")

SCRIPTS = Path(__file__).parent.parent / "scripts"


def rodar(*args):
    return subprocess.run(["bash", *map(str, args)], capture_output=True, text=True, encoding="utf-8", check=False)


def test_backup_cria_checksum_e_rotaciona(tmp_path):
    origem = tmp_path / "site"
    origem.mkdir()
    (origem / "index.html").write_text("oi")
    destino = tmp_path / "bkp"
    for i in range(3):
        # nomes com timestamp por segundo: força nomes distintos
        (destino).mkdir(exist_ok=True)
        (destino / f"site-2020010{i}-000000.tar.gz").write_text("velho")
    r = rodar(SCRIPTS / "backup.sh", "-s", origem, "-d", destino, "-k", "2")
    assert r.returncode == 0, r.stderr
    backups = sorted(destino.glob("site-*.tar.gz"))
    assert len(backups) == 2
    novos = [b for b in backups if not b.name.startswith("site-2020")]
    assert len(novos) == 1
    check = subprocess.run(["sha256sum", "-c", novos[0].name + ".sha256"], cwd=destino, check=False)
    assert check.returncode == 0


def test_backup_valida_argumentos(tmp_path):
    assert rodar(SCRIPTS / "backup.sh", "-s", tmp_path / "x", "-d", tmp_path).returncode != 0
    assert rodar(SCRIPTS / "backup.sh", "-s", tmp_path, "-d", tmp_path, "-k", "0").returncode != 0


def test_backup_simulacao_nao_grava(tmp_path):
    destino = tmp_path / "bkp"
    r = rodar(SCRIPTS / "backup.sh", "-s", tmp_path, "-d", destino, "-n")
    assert r.returncode == 0 and "simulação" in r.stdout
    assert not destino.exists()


def test_healthcheck_disco_limite_alto():
    r = rodar(SCRIPTS / "healthcheck.sh", "-l", "101")
    assert r.returncode == 0
    assert "disco" in r.stdout
