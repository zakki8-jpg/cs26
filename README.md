# CleanStock — Laundry Shop Inventory and Stock Transaction System

Desktop application built with **Python 3.13, PyQt6 and SQLite**.
Modules: Dashboard · Inventory · Categories · Suppliers · Stock In · Stock Out · Transaction History.

## 1. Install (Windows 11 + VS Code)
1. Unzip the folder and open it in VS Code (`File > Open Folder`).
2. Open the terminal (`Ctrl + ~`) and run:
   ```powershell
   py -m pip install -r requirements.txt
   ```
   (If you use a virtual environment: `py -m venv .venv`, `.venv\Scripts\activate`, then the line above.)
3. Make sure VS Code uses Python 3.13 (`Ctrl+Shift+P` > *Python: Select Interpreter*).

## 2. Run
```powershell
python cleanstock.py
```
(`py cleanstock.py` or double-clicking `Run_CleanStock.bat` also work.)

`cleanstock.db` is created automatically beside `cleanstock.py` the first time. **Your old `cleanstock.db`
can be copied into this folder and opened as-is — no records are lost.**
Use another file with `python cleanstock.py --db other.db`.

Optional demo data (great for screenshots):
```powershell
python tools/load_demo_data.py
```
It only adds data to an empty database.

## 3. How to use it
1. **Suppliers** – add the shops you buy from. **Categories** – defaults are pre-loaded; add your own.
2. **Inventory** – fill in the form and click *Add item*. Click a table row to edit or delete it.
3. **Stock In** – choose supplier + item, enter quantity, unit cost and date, then *Record Stock In*.
4. **Stock Out** – choose item, quantity and purpose, then *Record Stock Out*. Asking for more than is available is refused.
5. **Dashboard** – live totals and the low-stock alert table. **Transaction History** – filter All / Stock In / Stock Out, or search.

Business rules worth knowing
* Quantity changes **only** through Stock In / Stock Out (the edit form locks it) so history always adds up.
  A non-zero *opening quantity* on a new item is recorded as an "Adjustment · Opening balance".
* An item can be deleted only if it has never been stocked in/out. Categories/suppliers in use cannot be deleted.
* Low stock = quantity ≤ reorder level. Dates cannot be in the future.
* Stock In updates the item's unit cost to the latest purchase price.

## 4. Project layout
```
cleanstock.py            entry point
app/core/                database.py (DatabaseManager), validators.py, errors.py
app/services/            business logic: category, supplier, inventory, stock, reports
app/ui/                  theme.py, icons.py, widgets.py, notifier.py, main_window.py
app/ui/pages/            one class per screen (base_page, crud_page, ...)
tests/                   test_services.py, test_gui.py
tools/load_demo_data.py  sample data
docs/                    OOP_AND_DATABASE.md, TEST_REPORT.md, SCREENSHOT_GUIDE.md
```
Run the tests: `python -m unittest discover -s tests -v`

## 5. Troubleshooting
* `ModuleNotFoundError: No module named 'PyQt6'` – PyQt6 was installed into a different Python. Run `python -m pip install -r requirements.txt` using the same `python` you run the app with.
* Text unreadable on dark mode – fixed: the app forces its own light theme.
