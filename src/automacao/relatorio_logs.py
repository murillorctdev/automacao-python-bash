"""Lê logs de acesso (formato combinado do Nginx/Apache) e gera um resumo em Markdown ou JSON."""

from __future__ import annotations

import argparse
import gzip
import html
import json
import re
import sys
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO

LINHA = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<data>[^\]]+)\] '
    r'"(?P<metodo>[A-Z]+) (?P<caminho>\S+) [^"]*" (?P<status>\d{3}) (?P<bytes>\d+|-)'
)


@dataclass
class Resumo:
    total: int = 0
    invalidas: int = 0
    bytes: int = 0
    status: Counter = field(default_factory=Counter)
    caminhos: Counter = field(default_factory=Counter)
    ips: Counter = field(default_factory=Counter)
    erros: Counter = field(default_factory=Counter)

    @property
    def taxa_erro(self) -> float:
        falhas = sum(n for s, n in self.status.items() if s >= 500)
        return falhas / self.total if self.total else 0.0

    def to_dict(self, top: int = 5) -> dict:
        return {
            "total_requisicoes": self.total,
            "linhas_invalidas": self.invalidas,
            "bytes_enviados": self.bytes,
            "taxa_erro_5xx": round(self.taxa_erro, 4),
            "status": {str(k): v for k, v in sorted(self.status.items())},
            "top_caminhos": self.caminhos.most_common(top),
            "top_ips": self.ips.most_common(top),
            "top_erros": self.erros.most_common(top),
        }


def _seguro(valor: str) -> str:
    """Escapa o que vem do log (controlado por quem faz a requisição) antes de ir para o Markdown."""
    # Primeiro neutraliza a pontuação do Markdown com "\\", depois escapa o HTML (<, >, &, aspas).
    texto = re.sub(r"([\\`*_{}\[\]()#+\-.!|~])", r"\\\1", str(valor))
    return html.escape(texto)


def analisar(linhas: Iterable[str]) -> Resumo:
    r = Resumo()
    for linha in linhas:
        m = LINHA.match(linha)
        if not m:
            if linha.strip():
                r.invalidas += 1
            continue
        status = int(m["status"])
        caminho = m["caminho"].split("?", 1)[0]
        r.total += 1
        r.status[status] += 1
        r.caminhos[caminho] += 1
        r.ips[m["ip"]] += 1
        if m["bytes"] != "-":
            r.bytes += int(m["bytes"])
        if status >= 400:
            r.erros[f"{status} {caminho}"] += 1
    return r


def abrir(caminho: Path) -> TextIO:
    if caminho.suffix == ".gz":
        return gzip.open(caminho, "rt", encoding="utf-8", errors="replace")
    return caminho.open(encoding="utf-8", errors="replace")


def markdown(r: Resumo, top: int = 5) -> str:
    d = r.to_dict(top)
    out = [
        "# Relatório de acessos",
        "",
        f"- Requisições: **{d['total_requisicoes']}**",
        f"- Dados enviados: **{d['bytes_enviados'] / 1_048_576:.2f} MB**",
        f"- Taxa de erro 5xx: **{d['taxa_erro_5xx']:.2%}**",
        f"- Linhas ignoradas: {d['linhas_invalidas']}",
        "",
        "## Status HTTP",
        "",
        "| Status | Quantidade |",
        "|---|---|",
        *[f"| {s} | {n} |" for s, n in d["status"].items()],
    ]
    for titulo, chave in (("Páginas mais acessadas", "top_caminhos"),
                          ("IPs mais ativos", "top_ips"),
                          ("Erros mais frequentes", "top_erros")):
        out += ["", f"## {titulo}", ""]
        out += [f"{i}. <code>{_seguro(k)}</code> ({n})" for i, (k, n) in enumerate(d[chave], 1)] or ["Nenhum."]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("arquivos", nargs="*", type=Path, help="logs (.log ou .gz); sem nada, lê da entrada padrão")
    p.add_argument("-f", "--formato", choices=("md", "json"), default="md")
    p.add_argument("-t", "--top", type=int, default=5, help="quantos itens nos rankings")
    p.add_argument("-o", "--saida", type=Path, help="grava em arquivo em vez de mostrar")
    p.add_argument("--max-erro", type=float, help="sai com código 2 se a taxa 5xx passar deste valor (ex.: 0.05)")
    args = p.parse_args(argv)

    resumo = Resumo()
    fontes = args.arquivos or [None]
    for fonte in fontes:
        arq = sys.stdin if fonte is None else abrir(fonte)
        try:
            parcial = analisar(arq)
        finally:
            if fonte is not None:
                arq.close()
        resumo.total += parcial.total
        resumo.invalidas += parcial.invalidas
        resumo.bytes += parcial.bytes
        for nome in ("status", "caminhos", "ips", "erros"):
            getattr(resumo, nome).update(getattr(parcial, nome))

    texto = (json.dumps(resumo.to_dict(args.top), ensure_ascii=False, indent=2) + "\n"
             if args.formato == "json" else markdown(resumo, args.top))
    if args.saida:
        args.saida.write_text(texto, encoding="utf-8")
    else:
        sys.stdout.write(texto)

    if args.max_erro is not None and resumo.taxa_erro > args.max_erro:
        print(f"ALERTA: taxa 5xx {resumo.taxa_erro:.2%} acima de {args.max_erro:.2%}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
