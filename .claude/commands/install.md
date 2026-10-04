# Instalação

> Fonte completa: [`../context/commands.md`](../context/commands.md#install)

```bash
# API (de api/)
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"

# Dashboard (de dashboard/)
npm install

# Mobile (de app/)
flutter pub get
flutter pub run build_runner build --delete-conflicting-outputs
```
