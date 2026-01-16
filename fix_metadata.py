import os
import re

def replace_in_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Заменяем metadata на meta_data в контексте SQLAlchemy
    content = content.replace('.meta_data', '.meta_data')
    content = content.replace('meta_data=', 'meta_data=')
    content = content.replace('meta_data:', 'meta_data:')
    content = content.replace("'meta_data'", "'meta_data'")
    content = content.replace('"meta_data"', '"meta_data"')
    
    # Но не заменяем в других контекстах (например, в комментариях или строках)
    # Простые регулярные выражения для более точной замены
    content = re.sub(r'(\s)metadata(\s*[=:])', r'\1meta_data\2', content)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ Исправлен {file_path}")

# Исправляем все Python файлы
for root, dirs, files in os.walk('.'):
    for file in files:
        if file.endswith('.py'):
            file_path = os.path.join(root, file)
            replace_in_file(file_path)