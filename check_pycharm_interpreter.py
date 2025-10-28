"""
Script per verificare quale interprete Python stai usando
Esegui questo sia da PyCharm che dal terminale per confrontare
"""
import sys
import os

print("="*60)
print("VERIFICA INTERPRETE PYTHON")
print("="*60)
print(f"\nPython executable: {sys.executable}")
print(f"Python version: {sys.version}")
print(f"Python prefix: {sys.prefix}")
print(f"CONDA_PREFIX: {os.environ.get('CONDA_PREFIX', 'NOT SET')}")

# Verifica se è l'ambiente corretto
if "AdOpT-NET0_NonLinear-main" in sys.executable or "AdOpT-NET0_NonLinear-main" in sys.prefix:
    print("\n✅ AMBIENTE CORRETTO: AdOpT-NET0_NonLinear-main")
else:
    print("\n❌ AMBIENTE SBAGLIATO!")
    print(f"   Atteso: AdOpT-NET0_NonLinear-main")
    print(f"   Attuale: {sys.prefix}")

# Verifica SCIP
scip_path = os.path.join(sys.prefix, 'Library', 'bin', 'scip.exe')
if os.path.exists(scip_path):
    print(f"\n✅ SCIP trovato: {scip_path}")
else:
    print(f"\n❌ SCIP NON trovato in: {scip_path}")
    # Cerca dove è effettivamente SCIP
    possible_path = r"C:\Users\Masse007\.conda\envs\AdOpT-NET0_NonLinear-main\Library\bin\scip.exe"
    if os.path.exists(possible_path):
        print(f"   SCIP è qui: {possible_path}")
        print("   Ma Python non sta usando quell'ambiente!")

# Verifica adopt_net0
print("\n" + "="*60)
print("VERIFICA MODULI")
print("="*60)
try:
    # Aggiungi il path se necessario
    project_path = r"C:\Users\Masse007\Documents\Code\AdOpT-NET0_NonLinear-main"
    if project_path not in sys.path:
        sys.path.insert(0, project_path)

    import adopt_net0
    print("✅ adopt_net0 importato correttamente")
except ImportError as e:
    print(f"❌ adopt_net0 NON può essere importato: {e}")

print("\n" + "="*60)
print("ISTRUZIONI PER PYCHARM")
print("="*60)
print("""
Per configurare PyCharm con l'ambiente conda corretto:

1. Apri PyCharm
2. File → Settings (Ctrl+Alt+S)
3. Project: AdOpT-NET0_NonLinear-main → Python Interpreter
4. Clicca sull'ingranaggio ⚙️ in alto a destra → Add...
5. Seleziona "Conda Environment" nella barra laterale
6. Seleziona "Existing environment"
7. Nel campo "Interpreter:", clicca sui tre puntini ...
8. Naviga a: C:\\Users\\Masse007\\.conda\\envs\\AdOpT-NET0_NonLinear-main\\python.exe
9. Clicca OK → OK
10. Attendi che PyCharm reindicizzi (barra in basso)
11. Riprova a eseguire Small_try.py

OPPURE più veloce:

1. In basso a destra in PyCharm, clicca sull'interprete corrente
2. Seleziona "Add New Interpreter" → "Add Local Interpreter..."
3. Conda Environment → Existing
4. Seleziona: C:\\Users\\Masse007\\.conda\\envs\\AdOpT-NET0_NonLinear-main\\python.exe
""")
print("="*60)

