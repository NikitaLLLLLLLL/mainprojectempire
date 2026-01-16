# fix_routers.py
import os

files = [
    'handlers/user_commands.py',
    'handlers/mining.py',
    'handlers/payments.py',
    'handlers/admin.py',
    'handlers/games.py'
]

for file_path in files:
    if os.path.exists(file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Проверяем, есть ли уже роутер
        if 'router = Router()' not in content:
            # Добавляем импорт и роутер в начало
            lines = content.split('\n')
            new_lines = []
            
            # Ищем куда добавить импорт
            aiogram_import_added = False
            for line in lines:
                if 'from aiogram import' in line and not aiogram_import_added:
                    # Добавляем Router в импорт
                    if 'Router' not in line:
                        line = line.replace('from aiogram import', 'from aiogram import Router,')
                    aiogram_import_added = True
                elif 'import aiogram' in line and not aiogram_import_added:
                    # Альтернативный стиль импорта
                    new_lines.append('from aiogram import Router')
                    aiogram_import_added = True
                
                new_lines.append(line)
            
            # Если импорт не найден, добавляем в начало
            if not aiogram_import_added:
                new_lines.insert(0, 'from aiogram import Router')
            
            # Добавляем роутер после импортов
            for i, line in enumerate(new_lines):
                if line.strip() == '' or line.startswith('from ') or line.startswith('import '):
                    continue
                # Нашли первый не-импорт, вставляем перед ним
                new_lines.insert(i, '')
                new_lines.insert(i, 'router = Router()')
                break
            
            # Если не нашли куда вставить, добавляем в конец импортов
            else:
                # Находим последний импорт
                last_import_index = -1
                for i, line in enumerate(new_lines):
                    if line.startswith('from ') or line.startswith('import '):
                        last_import_index = i
                
                if last_import_index >= 0:
                    new_lines.insert(last_import_index + 1, '')
                    new_lines.insert(last_import_index + 2, 'router = Router()')
                else:
                    new_lines.insert(0, 'from aiogram import Router')
                    new_lines.insert(1, '')
                    new_lines.insert(2, 'router = Router()')
            
            new_content = '\n'.join(new_lines)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            print(f"✅ Добавлен роутер в: {file_path}")
        else:
            print(f"✓ Роутер уже есть в: {file_path}")
    else:
        print(f"✗ Файл не найден: {file_path}")