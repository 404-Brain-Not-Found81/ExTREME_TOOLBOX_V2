import json
import os
import tempfile
import threading
from pathlib import Path
DATA=Path(__file__).with_name("prompt_generator_defaults.json")
LOCK=threading.Lock()

class RequestError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def load_data():
    with DATA.open(encoding='utf-8') as file:
        return json.load(file)


def save_data(data):
    # Replace the complete file only after the new contents are written successfully.
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                                         dir=DATA.parent, prefix='.prompts-', suffix='.tmp', delete=False) as file:
            name = file.name
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write('\n')
            file.flush()
            os.fsync(file.fileno())
        os.replace(name, DATA)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def field(payload, key, limit):
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise RequestError(f'Ungültiges Feld: {key}.')
    return value.strip()


def change(data, payload):
    action = payload.get('action')
    category = field(payload, 'category', 200)
    group = next((g for g in data if g['name'] == category), None)
    if action == 'add':
        prompt = field(payload, 'prompt', 300)
        description = field(payload, 'description', 10000)
        if not prompt.startswith('/') or not prompt[1:].strip() or any(c in prompt for c in '\r\n\t'):
            raise RequestError('Der Kurzprompt muss mit / beginnen und einzeilig sein.')
        if any(prompt.casefold() in (p['prompt'].casefold(), p.get('prompt_en', p['prompt']).casefold())
               for g in data for p in g['prompts']):
            raise RequestError('Dieser Kurzprompt existiert bereits.', 409)
        if payload.get('newCategory') is True:
            if any(category.casefold() in (g['name'].casefold(), g.get('name_en', g['name']).casefold())
                   for g in data):
                raise RequestError('Diese Kategorie existiert bereits.', 409)
            group = {'name': category, 'prompts': []}
            data.append(group)
        elif group is None:
            raise RequestError('Die gewählte Kategorie existiert nicht mehr.', 409)
        group['prompts'].append({'prompt': prompt, 'description': description})
    elif action == 'deleteCategory':
        if group is None:
            raise RequestError('Die Kategorie existiert nicht mehr.', 409)
        data.remove(group)
    elif action == 'deletePrompt':
        prompt = field(payload, 'prompt', 300)
        if group is None:
            raise RequestError('Die Kategorie existiert nicht mehr.', 409)
        entry = next((p for p in group['prompts'] if p['prompt'] == prompt), None)
        if entry is None:
            raise RequestError('Der Kurzprompt existiert nicht mehr.', 409)
        group['prompts'].remove(entry)
    else:
        raise RequestError('Unbekannte Aktion.')
    return data


