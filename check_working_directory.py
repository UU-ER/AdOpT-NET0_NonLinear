"""
Script per verificare la working directory in PyCharm
"""
import os
import sys

print("="*60)
print("VERIFICA WORKING DIRECTORY")
print("="*60)
print(f"\nCurrent working directory: {os.getcwd()}")
print(f"Script location: {os.path.dirname(os.path.abspath(__file__))}")
print(f"sys.path[0]: {sys.path[0]}")

# Verifica se siamo nella directory corretta
expected_dir = r"C:\Users\Masse007\Documents\Code\AdOpT-NET0_NonLinear-main"
current_dir = os.getcwd()

if expected_dir.lower() in current_dir.lower():
    print(f"\n✅ Working directory corretta!")
else:
    print(f"\n⚠️ Working directory potrebbe essere sbagliata")
    print(f"   Attesa: {expected_dir}")
    print(f"   Attuale: {current_dir}")
    print("\n   SOLUZIONE:")
    print("   1. In PyCharm: Run → Edit Configurations...")
    print("   2. Cerca 'Working directory'")
    print(f"   3. Imposta a: {expected_dir}")

# Verifica che adopt_net0 sia nel path
print("\n" + "="*60)
print("VERIFICA sys.path")
print("="*60)
adopt_path_found = False
for path in sys.path:
    if "AdOpT-NET0_NonLinear-main" in path:
        print(f"✅ {path}")
        adopt_path_found = True

if not adopt_path_found:
    print("⚠️ Il path di AdOpT-NET0 non è in sys.path")
    print(f"   Aggiungi manualmente: sys.path.insert(0, '{expected_dir}')")

# Test import adopt_net0
print("\n" + "="*60)
print("TEST IMPORT")
print("="*60)
try:
    import adopt_net0
    print("✅ adopt_net0 importato correttamente")
    print(f"   Location: {adopt_net0.__file__}")
except ImportError as e:
    print(f"❌ Errore import: {e}")
    # Prova ad aggiungere il path
    if expected_dir not in sys.path:
        sys.path.insert(0, expected_dir)
        print(f"   Aggiunto {expected_dir} a sys.path")
        try:
            import adopt_net0
            print("   ✅ Ora adopt_net0 funziona!")
        except:
            print("   ❌ Ancora non funziona")

print("\n" + "="*60)
print("TUTTO OK! Puoi eseguire Small_try.py da PyCharm")
print("="*60)

