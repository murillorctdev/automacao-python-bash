import gzip
import json
from pathlib import Path

from automacao.relatorio_logs import analisar, main

EXEMPLO = Path(__file__).parent.parent / "exemplos" / "access.log"


def test_analisar_exemplo():
    r = analisar(EXEMPLO.read_text(encoding="utf-8").splitlines())
    assert r.total == 5
    assert r.invalidas == 1
    assert r.status[200] == 2
    assert r.caminhos["/contato"] == 1  # query string removida
    assert r.taxa_erro == 0.2


def test_json_e_alerta(tmp_path, capsys):
    gz = tmp_path / "a.log.gz"
    with gzip.open(gz, "wt", encoding="utf-8") as f:
        f.write(EXEMPLO.read_text(encoding="utf-8"))
    code = main([str(gz), "-f", "json", "--max-erro", "0.1"])
    dados = json.loads(capsys.readouterr().out)
    assert code == 2
    assert dados["total_requisicoes"] == 5


def test_markdown_gera_arquivo(tmp_path):
    saida = tmp_path / "r.md"
    assert main([str(EXEMPLO), "-o", str(saida)]) == 0
    assert "# Relatório de acessos" in saida.read_text(encoding="utf-8")
