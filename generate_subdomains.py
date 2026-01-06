#!/usr/bin/env python3
import argparse
import json
import itertools
import sys
import os
from tqdm import tqdm

def generate_subdomains_stream(words, templates, domain, levels, max_count=None):
    """
    Генератор субдоменов потоково.
    Возвращает кортеж (subdomain, level).
    """
    total_generated = 0
    
    # Генерация субдоменов для уровня 1 (шаблоны)
    if 1 in levels:
        for template in templates:
            arity = template.count('{word}')
            if arity == 0:
                continue
            
            for combo in itertools.product(words, repeat=arity):
                part = template
                for word in combo:
                    part = part.replace('{word}', word, 1)
                
                subdomain = part + '.' + domain
                yield subdomain, 1
                total_generated += 1
                if max_count is not None and total_generated >= max_count:
                    return
    
    # Для уровней > 1 (простые комбинации слов через точку)
    for level in sorted(levels):
        if level > 1:
            for combo in itertools.product(words, repeat=level):
                subdomain = '.'.join(combo) + '.' + domain
                yield subdomain, level
                total_generated += 1
                if max_count is not None and total_generated >= max_count:
                    return

def main():
    parser = argparse.ArgumentParser(description='Генератор мутаций субдоменов на основе списка слов и правил.')
    parser.add_argument('input_file', help='Путь к файлу со словами (по одному на строку)')
    parser.add_argument('-d', '--domain', required=True, help='Суффикс домена, например example.com')
    parser.add_argument('-l', '--level', type=int, nargs='+', choices=[1, 2, 3], required=True, help='Глубина (уровни): один или несколько из 1, 2, 3 (например, -l 1 2)')
    parser.add_argument('-o', '--output', help='Опциональный файл вывода (иначе на stdout).')
    parser.add_argument('-m', '--max', type=int, default=None, help='Максимальное количество субдоменов для генерации (по умолчанию без ограничения).')

    args = parser.parse_args()

    # Загрузка конфига
    config_path = 'config.json'
    if not os.path.exists(config_path):
        print(f"Ошибка: {config_path} не найден.", file=sys.stderr)
        sys.exit(1)
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    templates = config.get('templates', [])

    # Чтение слов
    try:
        with open(args.input_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"Ошибка: Файл '{args.input_file}' не найден.", file=sys.stderr)
        sys.exit(1)

    words = [line.strip() for line in lines if line.strip()]
    words = list(set(words))  # Удаление дубликатов
    if not words:
        print("Слова в файле не найдены.", file=sys.stderr)
        sys.exit(1)

    if args.max is not None:
        print(f"Ограничение на количество субдоменов: {args.max:,}", file=sys.stderr)

    # Потоковая генерация и запись
    output_file = None
    if args.output:
        try:
            output_file = open(args.output, 'w', encoding='utf-8')
        except IOError as e:
            print(f"Ошибка открытия файла для записи: {e}", file=sys.stderr)
            sys.exit(1)
    
    level_counts = {level: 0 for level in args.level}
    total_written = 0
    
    pbar_total = args.max if args.max is not None else None
    try:
        with tqdm(total=pbar_total, desc="Генерация субдоменов", unit=" доменов") as pbar:
            for subdomain, level in generate_subdomains_stream(words, templates, args.domain, args.level, args.max):
                level_counts[level] += 1
                total_written += 1
                pbar.update(1)
                
                if output_file:
                    output_file.write(subdomain + '\n')
                else:
                    print(subdomain)
    except KeyboardInterrupt:
        print("\nГенерация прервана пользователем.", file=sys.stderr)
    finally:
        if output_file:
            output_file.close()
            print(f"\nСгенерировано {total_written:,} субдоменов, сохранено в {args.output}", file=sys.stderr)
        else:
            print(f"\nСгенерировано {total_written:,} субдоменов.", file=sys.stderr)
    
    # Статистика по уровням
    print("\nСтатистика по уровням:", file=sys.stderr)
    for level in sorted(args.level):
        print(f"  Уровень {level}: {level_counts[level]:,} субдоменов", file=sys.stderr)

if __name__ == '__main__':
    main()
