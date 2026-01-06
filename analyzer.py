#!/usr/bin/env python3
import argparse
import re
import sys
from collections import Counter, defaultdict
from typing import List, Set, Dict, Tuple

def extract_words_from_component(component: str) -> List[str]:
    """
    Извлекает слова из компонента субдомена.
    Разделители: дефис '-', подчеркивание '_', границы буква-цифра.
    Примеры:
        'dev-test' -> ['dev', 'test']
        'qa1-test-prod' -> ['qa1', 'test', 'prod']
        'dev01' -> ['dev01']
        'api_v2' -> ['api', 'v2']
    """
    # Заменяем подчеркивание на дефис для единообразия
    normalized = component.replace('_', '-')
    # Разделяем по дефисам
    parts = normalized.split('-')
    words = []
    for part in parts:
        if not part:
            continue
        # Дополнительно разделяем по границам буква-цифра
        # Регулярное выражение: разделяем на группы букв и цифр
        # Например, 'qa1' -> ['qa', '1'], но мы хотим сохранить как 'qa1'
        # Поэтому сначала пробуем разделить, а потом склеиваем обратно, если нужно
        subparts = re.findall(r'[a-zA-Z]+|\d+', part)
        if len(subparts) > 1:
            # Если есть смесь букв и цифр, сохраняем как отдельные слова?
            # По твоему примеру 'qa1' должно остаться одним словом, а не 'qa' и '1'
            # Поэтому оставляем как есть
            words.append(part)
        else:
            words.append(part)
    return words

def analyze_subdomains(subdomains: List[str]) -> Dict:
    """
    Анализирует список субдоменов и возвращает статистику.
    """
    word_counter = Counter()
    pattern_counter = Counter()
    level_counter = Counter()
    component_patterns = defaultdict(Counter)
    
    for subdomain in subdomains:
        # Удаляем доменную часть (domain_base.tld)
        parts = subdomain.split('.')
        if len(parts) < 3:
            continue  # Минимум: subdomain.domain.tld или domain.tld
        domain_tld = parts[-1]
        domain_base = parts[-2]
        subdomain_parts = parts[:-2]  # Только реальные субдомены (исключаем domain_base.tld)
        
        # Уровень (количество частей субдомена)
        level = len(subdomain_parts)
        if level == 0:
            continue
        level_counter[level] += 1
        
        # Анализ каждой части субдомена
        for component in subdomain_parts:
            words = extract_words_from_component(component)
            # Добавляем слова в словарь
            for word in words:
                word_counter[word] += 1
            
            # Определяем паттерн компонента по количеству дефисов и цифр
            normalized = component.replace('_', '-')
            hyphen_count = normalized.count('-')
            has_digits = bool(re.search(r'\d', normalized))
            if hyphen_count == 0:
                if normalized.isdigit():
                    pattern = 'digits'
                elif has_digits:
                    pattern = 'word+digits'
                else:
                    pattern = 'word'
            else:
                base_pattern = 'word' + '-word' * hyphen_count
                pattern = base_pattern if not has_digits else base_pattern + '+digits'
            
            pattern_counter[pattern] += 1
            component_patterns[level][pattern] += 1
    
    return {
        'words': word_counter,
        'patterns': pattern_counter,
        'levels': level_counter,
        'component_patterns_by_level': dict(component_patterns),
        'total_subdomains': len(subdomains),
        'unique_words': len(word_counter),
    }

def main():
    parser = argparse.ArgumentParser(
        description='Анализатор субдоменов: извлекает слова и паттерны из найденных субдоменов.'
    )
    parser.add_argument(
        'input_file',
        help='Файл со списком субдоменов (по одному на строку)'
    )
    parser.add_argument(
        '-o', '--output',
        help='Файл для сохранения извлеченных слов (по одному на строку). Если не указан, вывод на экран.'
    )
    parser.add_argument(
        '-s', '--stats',
        action='store_true',
        help='Показать подробную статистику анализа'
    )
    
    args = parser.parse_args()
    
    # Чтение субдоменов
    try:
        with open(args.input_file, 'r', encoding='utf-8') as f:
            subdomains = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"Ошибка: файл '{args.input_file}' не найден.", file=sys.stderr)
        sys.exit(1)
    
    if not subdomains:
        print("Файл не содержит субдоменов.", file=sys.stderr)
        sys.exit(1)
    
    # Анализ
    analysis = analyze_subdomains(subdomains)
    
    # Вывод статистики
    if args.stats:
        print(f"=== Статистика анализа ===")
        print(f"Всего субдоменов: {analysis['total_subdomains']}")
        print(f"Уникальных слов: {analysis['unique_words']}")
        print()
        
        print("Уровни субдоменов:")
        for level, count in sorted(analysis['levels'].items()):
            print(f"  Уровень {level}: {count} субдоменов")
        print()
        
        print("Все паттерны компонентов:")
        for pattern, count in analysis['patterns'].most_common():
            print(f"  {pattern}: {count}")
        print()
        
        print("Топ-20 самых частых слов:")
        for word, count in analysis['words'].most_common(20):
            print(f"  {word}: {count}")
        print()
    
    # Извлечение слов для словаря
    words = list(analysis['words'].keys())
    words.sort()

    # Вывод слов
    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                for word in words:
                    f.write(word + '\n')
            print(f"Извлечено {len(words)} слов, сохранено в {args.output}")
        except IOError as e:
            print(f"Ошибка записи в файл: {e}", file=sys.stderr)
            sys.exit(1)
    else:

        print(f"\nВсего извлечено {len(words)} уникальных слов.")

if __name__ == '__main__':
    main()
