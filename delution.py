"""Случайное разбавление системы .mfsys немагнитными вакансиями."""

import argparse
import random
from decimal import Decimal, InvalidOperation
from pathlib import Path


def parse_percent(text):
    try:
        x = Decimal(text.replace(",", "."))
    except InvalidOperation:
        raise argparse.ArgumentTypeError("ожидается число от 0 до 100") from None
    if not x.is_finite() or not 0 <= x <= 100:
        raise argparse.ArgumentTypeError("процент должен быть от 0 до 100")
    return x


def read_system(path):
    if path.suffix.lower() != ".mfsys":
        raise ValueError("ожидается файл с расширением .mfsys")

    header = {}
    parts = []
    with path.open(encoding="utf-8-sig") as source:
        if source.readline().strip() != "[header]":
            raise ValueError("нет секции [header]")
        for line in source:
            if line.strip() == "[parts]":
                break
            if line.strip():
                key, value = line.split("=", 1)
                header[key.strip()] = value.strip()
        else:
            raise ValueError("нет секции [parts]")

        for line in source:
            if not line.strip():
                continue
            fields = line.split()
            if len(fields) != 8 or int(fields[0]) != len(parts):
                raise ValueError(f"некорректная запись спина {len(parts)} в [parts]")
            # Сохраняем исходную точность координат и магнитных моментов.
            parts.append(line.strip()[len(fields[0]):])

    if "size" not in header or int(header["size"]) != len(parts):
        raise ValueError("size не совпадает с числом спинов в [parts]")
    return header, parts


def dilute(path, x, seed=None):
    header, parts = read_system(path)
    size = len(parts)
    removed = int(size * x / 100)
    indices = list(range(size))
    if removed:
        random.Random(seed).shuffle(indices)
        del indices[:removed]
        indices.sort()

    header["size"] = str(len(indices))
    # Генератор Cairo также записывает по одному символу на спин в minscale.
    for key in ("state", "minstate", "maxstate", "minscale"):
        value = header.get(key)
        if value:
            if len(value) != size:
                raise ValueError(f"длина {key} не совпадает с size")
            header[key] = "".join(value[i] for i in indices)

    name = path.stem.removesuffix(f"_N{size}")
    stem = f"{name}_x{x}_N{len(indices)}"
    output = path.with_name(f"{stem}.mfsys")
    number = 2
    while output.exists():
        output = path.with_name(f"{stem}_{number}.mfsys")
        number += 1

    with output.open("x", encoding="utf-8") as result:
        result.write("[header]\n")
        for key, value in header.items():
            result.write(f"{key}={value}\n")
        result.write("[parts]\n")
        for new_id, old_id in enumerate(indices):
            result.write(f"{new_id}{parts[old_id]}\n")
    return output, removed, len(indices)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="путь к исходному файлу .mfsys")
    parser.add_argument("x", type=parse_percent, help="процент вакансий от 0 до 100")
    parser.add_argument("--seed", type=int, help="начальное значение генератора случайных чисел")
    args = parser.parse_args()
    try:
        output, removed, remaining = dilute(args.file, args.x, args.seed)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"Удалено спинов: {removed}. Осталось: {remaining}.")
    print(f"Файл сохранён: {output}")


if __name__ == "__main__":
    main()
