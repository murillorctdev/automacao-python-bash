"""Organiza os arquivos de uma pasta em subpastas por tipo (Imagens, Documentos...)."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

CATEGORIAS: dict[str, set[str]] = {
    "Imagens": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".heic"},
    "Documentos": {".pdf", ".doc", ".docx", ".txt", ".md", ".odt", ".rtf"},
    "Planilhas": {".xls", ".xlsx", ".csv", ".ods"},
    "Apresentacoes": {".ppt", ".pptx", ".odp", ".key"},
    "Videos": {".mp4", ".mov", ".avi", ".mkv", ".webm"},
    "Audios": {".mp3", ".wav", ".flac", ".ogg", ".m4a"},
    "Compactados": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Codigo": {".py", ".js", ".ts", ".html", ".css", ".json", ".sh", ".sql"},
}
OUTROS = "Outros"


def categoria(arquivo: Path) -> str:
    ext = arquivo.suffix.lower()
    for nome, exts in CATEGORIAS.items():
        if ext in exts:
            return nome
    return OUTROS


def _ocupado(caminho: Path) -> bool:
    # exists() devolve False para link simbólico quebrado; ele também conta como ocupado.
    return caminho.exists() or caminho.is_symlink()


def destino_livre(destino: Path) -> Path:
    """Evita sobrescrever: foto.png vira foto (1).png, foto (2).png..."""
    if not _ocupado(destino):
        return destino
    n = 1
    while True:
        candidato = destino.with_name(f"{destino.stem} ({n}){destino.suffix}")
        if not _ocupado(candidato):
            return candidato
        n += 1


def organizar(pasta: Path, simular: bool = False) -> list[tuple[Path, Path]]:
    """Move cada arquivo da raiz de `pasta` para a subpasta da sua categoria.

    Retorna a lista de movimentos (origem, destino). Com `simular=True`, nada é movido.
    """
    if not pasta.is_dir():
        raise NotADirectoryError(pasta)
    movimentos: list[tuple[Path, Path]] = []
    for item in sorted(pasta.iterdir()):
        # Links simbólicos ficam onde estão: movê-los quebraria alvos relativos.
        if item.is_symlink() or not item.is_file() or item.name.startswith("."):
            continue
        alvo_dir = pasta / categoria(item)
        alvo = destino_livre(alvo_dir / item.name)
        movimentos.append((item, alvo))
        if not simular:
            alvo_dir.mkdir(exist_ok=True)
            shutil.move(str(item), str(alvo))
    return movimentos


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pasta", type=Path, help="pasta a organizar (ex.: ~/Downloads)")
    p.add_argument("-n", "--simular", action="store_true", help="só mostra o que faria")
    args = p.parse_args(argv)

    movs = organizar(args.pasta.expanduser(), simular=args.simular)
    prefixo = "[simulação] " if args.simular else ""
    for origem, destino in movs:
        print(f"{prefixo}{origem.name} -> {destino.parent.name}/{destino.name}")
    print(f"{prefixo}{len(movs)} arquivo(s) {'seriam movidos' if args.simular else 'movidos'}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
