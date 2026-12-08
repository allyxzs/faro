"""Read-only duplicate discovery and reporting."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

from rich.console import Console
from rich.table import Table

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}


@dataclass(frozen=True)
class FileInfo:
    path: str
    size: int


def walk_files(roots: list[Path], min_size: int, exclude: list[str]) -> tuple[list[FileInfo], list[str]]:
    files: list[FileInfo] = []
    warnings: list[str] = []
    seen: set[tuple[int, int]] = set()
    for root in roots:
        if not root.exists():
            warnings.append(f"Caminho ausente: {root}")
            continue
        paths: Iterable[Path]
        if root.is_file():
            paths = [root]
        else:
            def iterator() -> Iterable[Path]:
                for directory, dirs, names in os.walk(root, followlinks=False):
                    dirs[:] = sorted(d for d in dirs if not Path(directory, d).is_symlink())
                    for name in sorted(names):
                        yield Path(directory, name)
            paths = iterator()
        for path in paths:
            if path.is_symlink() or any(path.match(pattern) for pattern in exclude):
                continue
            try:
                stat = path.stat()
                if not path.is_file() or stat.st_size < min_size:
                    continue
                identity = (stat.st_dev, stat.st_ino)
                if identity in seen:
                    continue
                seen.add(identity)
                files.append(FileInfo(str(path.resolve()), stat.st_size))
            except OSError as error:
                warnings.append(f"Não foi possível ler {path}: {error}")
    return files, warnings


def digest_file(item: FileInfo) -> str:
    digest = hashlib.sha256()
    path = Path(item.path)
    before = path.stat()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise OSError("arquivo alterado durante a leitura")
    return digest.hexdigest()


def exact_groups(files: list[FileInfo]) -> tuple[list[list[FileInfo]], list[str]]:
    by_size: dict[int, list[FileInfo]] = defaultdict(list)
    for item in files:
        by_size[item.size].append(item)
    groups: list[list[FileInfo]] = []
    errors: list[str] = []
    for size, candidates in sorted(by_size.items()):
        if len(candidates) < 2:
            continue
        by_digest: dict[str, list[FileInfo]] = defaultdict(list)
        for item in candidates:
            try:
                by_digest[digest_file(item)].append(item)
            except OSError as error:
                errors.append(f"Ignorado {item.path}: {error}")
        groups.extend(group for group in by_digest.values() if len(group) > 1)
    groups.sort(key=lambda group: (-(len(group) - 1) * group[0].size, group[0].path))
    return groups, errors


def image_hash(path: str) -> int:
    from PIL import Image, ImageOps

    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image).convert("L").resize((9, 8))
        pixels = list(image.getdata())
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | int(pixels[row * 9 + col] > pixels[row * 9 + col + 1])
    return bits


def similar_images(files: list[FileInfo], threshold: int) -> tuple[list[list[FileInfo]], list[str]]:
    images: list[tuple[FileInfo, int]] = []
    warnings: list[str] = []
    for item in files:
        if Path(item.path).suffix.lower() not in IMAGE_SUFFIXES:
            continue
        try:
            images.append((item, image_hash(item.path)))
        except Exception as error:
            warnings.append(f"Imagem ignorada {item.path}: {error}")
    parent = list(range(len(images)))

    def find(index: int) -> int:
        while index != parent[index]:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for i in range(len(images)):
        for j in range(i + 1, len(images)):
            if (images[i][1] ^ images[j][1]).bit_count() <= threshold:
                parent[find(j)] = find(i)
    clusters: dict[int, list[FileInfo]] = defaultdict(list)
    for i, (item, _) in enumerate(images):
        clusters[find(i)].append(item)
    return [g for g in clusters.values() if len(g) > 1], warnings


def make_report(roots: list[Path], min_size: int, exclude: list[str], images: bool, threshold: int) -> dict:
    files, warnings = walk_files(roots, min_size, exclude)
    exact, errors = exact_groups(files)
    warnings.extend(errors)
    similar: list[list[FileInfo]] = []
    if images:
        try:
            similar, errors = similar_images(files, threshold)
            warnings.extend(errors)
        except ImportError as error:
            raise RuntimeError("Comparação de imagens requer: pip install 'faro-dupes[images]'") from error
    return {
        "version": "1.0.0",
        "roots": [str(root.resolve()) for root in roots],
        "files_scanned": len(files),
        "bytes_reclaimable_exact": sum((len(group) - 1) * group[0].size for group in exact),
        "exact": [[asdict(item) for item in group] for group in exact],
        "similar_images": [[asdict(item) for item in group] for group in similar],
        "warnings": warnings,
    }


def render(report: dict, console: Console) -> None:
    console.print("\n[bold cyan]◉ FARO[/]  [dim]seu mapa de arquivos repetidos[/]\n")
    console.print(f"Arquivos analisados: [bold]{report['files_scanned']}[/]   Duplicatas exatas: [bold]{len(report['exact'])} grupos[/]")
    console.print(f"Espaço potencial: [bold green]{report['bytes_reclaimable_exact'] / 1048576:.2f} MiB[/] [dim](mantendo uma cópia por grupo)[/]")
    for title, key in [("Duplicatas exatas", "exact"), ("Imagens visualmente parecidas", "similar_images")]:
        if not report[key]:
            continue
        table = Table(title=title, show_lines=True)
        table.add_column("Grupo", style="cyan", width=7)
        table.add_column("Arquivos")
        for number, group in enumerate(report[key], 1):
            table.add_row(str(number), "\n".join(item["path"] for item in group))
        console.print(table)
    for warning in report["warnings"]:
        console.print(f"[yellow]Aviso:[/] {warning}")
    console.print("[dim]Análise somente leitura: nenhum arquivo foi alterado.[/]")


def export(report: dict, destination: Path) -> None:
    if destination.suffix.lower() == ".json":
        destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif destination.suffix.lower() == ".csv":
        with destination.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["tipo", "grupo", "caminho", "bytes"])
            for kind in ("exact", "similar_images"):
                for number, group in enumerate(report[kind], 1):
                    for item in group:
                        writer.writerow([kind, number, item["path"], item["size"]])
    else:
        raise ValueError("Use uma extensão .json ou .csv para o relatório")


def main() -> None:
    parser = argparse.ArgumentParser(prog="faro", description="Encontre duplicatas sem alterar seus arquivos.")
    parser.add_argument("paths", nargs="+", type=Path, help="Pastas ou arquivos a analisar")
    parser.add_argument("--images", action="store_true", help="Agrupar imagens visualmente parecidas (requer Pillow)")
    parser.add_argument("--threshold", type=int, default=5, help="Distância perceptual de 0 a 64 (padrão: 5)")
    parser.add_argument("--min-size", type=int, default=1, help="Tamanho mínimo em bytes")
    parser.add_argument("--exclude", action="append", default=[], help="Padrão glob de exclusão; repita a opção")
    parser.add_argument("--output", type=Path, help="Exportar relatório .json ou .csv")
    args = parser.parse_args()
    if not 0 <= args.threshold <= 64 or args.min_size < 0:
        parser.error("--threshold deve estar entre 0 e 64; --min-size não pode ser negativo")
    try:
        report = make_report(args.paths, args.min_size, args.exclude, args.images, args.threshold)
        render(report, Console())
        if args.output:
            export(report, args.output)
            Console().print(f"[green]Relatório salvo em {args.output}[/]")
    except (RuntimeError, ValueError, OSError) as error:
        Console(stderr=True).print(f"[red]Erro:[/] {error}")
        sys.exit(2)


if __name__ == "__main__":
    main()
