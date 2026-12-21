from pathlib import Path

from automacao.organizar import categoria, organizar


def test_categoria_por_extensao():
    assert categoria(Path("a.PNG")) == "Imagens"
    assert categoria(Path("b.pdf")) == "Documentos"
    assert categoria(Path("c.xyz")) == "Outros"


def test_organizar_move_e_nao_sobrescreve(tmp_path):
    (tmp_path / "foto.png").write_text("1")
    (tmp_path / "Imagens").mkdir()
    (tmp_path / "Imagens" / "foto.png").write_text("antiga")
    (tmp_path / "nota.txt").write_text("2")
    (tmp_path / ".oculto").write_text("x")

    movs = organizar(tmp_path)

    assert len(movs) == 2
    assert (tmp_path / "Imagens" / "foto (1).png").read_text() == "1"
    assert (tmp_path / "Imagens" / "foto.png").read_text() == "antiga"
    assert (tmp_path / "Documentos" / "nota.txt").exists()
    assert (tmp_path / ".oculto").exists()


def test_simular_nao_move(tmp_path):
    (tmp_path / "a.mp3").write_text("x")
    movs = organizar(tmp_path, simular=True)
    assert movs and (tmp_path / "a.mp3").exists()
    assert not (tmp_path / "Audios").exists()
