import os
P = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Plots\results_figures\extended_abstract.py"
NEW = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ea_ref_two_panel.py"), encoding="utf-8").read().rstrip("\n")
raw = open(P, encoding="utf-8", newline="").read()
src = raw.replace("\r\n", "\n")
i = src.index("def ea_reference_profile(cases):")
j = src.index("\n\n\ndef ", i)
src = src[:i] + NEW + src[j:]
open(P, "w", encoding="utf-8", newline="").write(src.replace("\n", "\r\n"))
print("swapped")
