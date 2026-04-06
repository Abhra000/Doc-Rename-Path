import csv, os, re, shutil, sys

# ── CONFIG ──────────────────────────────────────────────
POLICY_FOLDER  = "Policy"
RENAMED_FOLDER = "Renamed"
FAILED_FILE    = "Failed.txt"
CSV_FILE       = "policy_name.csv"
# ────────────────────────────────────────────────────────

# Always run from the folder where this script lives
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def sanitize(name):
    return re.sub(r'[\\/:*?"<>|]', '-', name).strip()

print("=" * 60)
print("  PDF Rename Tool")
print(f"  Folder: {os.getcwd()}")
print("=" * 60)

# ── Check files exist ────────────────────────────────────
if not os.path.exists(CSV_FILE):
    input(f"\nERROR: '{CSV_FILE}' not found!\nFiles here: {os.listdir('.')}\n\nPress Enter to exit...")
    raise SystemExit

if not os.path.exists(POLICY_FOLDER):
    input(f"\nERROR: '{POLICY_FOLDER}' folder not found!\nFiles here: {os.listdir('.')}\n\nPress Enter to exit...")
    raise SystemExit

os.makedirs(RENAMED_FOLDER, exist_ok=True)

# ── Read CSV - auto detect encoding and delimiter ────────
with open(CSV_FILE, 'rb') as f:
    raw = f.read()

encoding = 'utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'

with open(CSV_FILE, encoding=encoding, errors='replace') as f:
    first_line = f.readline()
delimiter = '\t' if '\t' in first_line else ','
print(f"\nCSV delimiter: {'TAB' if delimiter == chr(9) else 'COMMA'}")

# ── Build PDF map: stem (no extension) -> filename ───────
pdf_map = {}
for f in os.listdir(POLICY_FOLDER):
    if f.lower().endswith('.pdf'):
        stem = os.path.splitext(f)[0]   # exact filename without .pdf
        # Store with both underscore and slash versions as keys
        pdf_map[stem]                  = f   # e.g. 3005_433352902_00_000
        pdf_map[stem.replace('_', '/')] = f  # e.g. 3005/433352902/00/000

print(f"PDFs found   : {len(set(pdf_map.values()))}")

# ── Match and copy ───────────────────────────────────────
csv_ids = set()
renamed = 0
seen = set()

with open(CSV_FILE, encoding=encoding, errors='replace') as f:
    for row in csv.reader(f, delimiter=delimiter):
        if len(row) < 2:
            continue
        name = row[0].strip().strip('"').strip()
        uid  = row[1].strip().strip('"').strip()

        if not uid:
            continue

        # Register both slash and underscore versions
        csv_ids.add(uid)
        csv_ids.add(uid.replace('/', '_'))
        csv_ids.add(uid.replace('_', '/'))

        if uid in seen:
            continue
        seen.add(uid)

        # Try matching with underscore and slash versions
        match_key = uid if uid in pdf_map else \
                    uid.replace('/', '_') if uid.replace('/', '_') in pdf_map else \
                    uid.replace('_', '/') if uid.replace('_', '/') in pdf_map else None

        if match_key:
            src      = os.path.join(POLICY_FOLDER, pdf_map[match_key])
            dst_name = sanitize(name) + ".pdf"
            dst      = os.path.join(RENAMED_FOLDER, dst_name)

            if os.path.exists(dst):
                dst_name = sanitize(name) + f"_{uid.replace('/', '_')}.pdf"
                dst      = os.path.join(RENAMED_FOLDER, dst_name)

            shutil.copy2(src, dst)
            print(f"OK   : {pdf_map[match_key]}  ->  {dst_name}")
            renamed += 1
        else:
            print(f"MISS : No PDF found for '{uid}' / '{name}'")

# ── Write Failed.txt ─────────────────────────────────────
failed = []
for f in sorted(set(pdf_map.values())):
    stem = os.path.splitext(f)[0]
    if stem not in csv_ids and stem.replace('_', '/') not in csv_ids:
        failed.append(f)

with open(FAILED_FILE, 'w', encoding='utf-8') as f:
    f.write("PDFs that could not be renamed\n")
    f.write(f"Total failed: {len(failed)}\n")
    f.write("=" * 70 + "\n\n")
    for fname in failed:
        stem = os.path.splitext(fname)[0]
        f.write(f"File   : {fname}\n")
        f.write(f"Reason : ID '{stem}' not found in {CSV_FILE}\n")
        f.write("-" * 70 + "\n")

print()
print("=" * 60)
print(f"  Renamed : {renamed} files  ->  '{RENAMED_FOLDER}' folder")
print(f"  Failed  : {len(failed)} PDFs  ->  '{FAILED_FILE}'")
print("=" * 60)
input("\nPress Enter to close...")