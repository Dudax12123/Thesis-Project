"""AA-2: tables.py gains ea_validation_timeline in EA_TABLES (the thesis table, unchanged)."""
P = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Plots\results_figures\tables.py"
raw = open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
src = raw.replace("\r\n", "\n")
func = '''def ea_validation_timeline(cases):
    """The thesis's event-time table, unchanged, for the abstract's validation
    subsection (Extended Abstract, review AA-2, 2026-10-24)."""
    return validation_timeline(cases)
'''
old = "\n\nEA_TABLES = [ea_all_cases, ea_architecture_cost]\n"
assert src.count(old) == 1
src = src.replace(old, "\n\n" + func + "\n\nEA_TABLES = [ea_all_cases, ea_architecture_cost, ea_validation_timeline]\n")
open(P, "w", encoding="utf-8", newline="").write(src.replace("\n", "\r\n") if crlf else src)
print("code patched")
