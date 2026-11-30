import os
H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
M = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract\ExtendedAbstract.tex"
src = open(M, encoding="utf-8", newline="").read().replace("\r\n", "\n")
OLD = "\\usepackage{float}\n"
assert src.count(OLD) == 1
NEW = r"""\usepackage{float}

%% Float placement for a two-column page with many figures (review AE-1).
% twocolumn sets \flushbottom, which stretches the space around floats to make
% every column end at the same height: the blank gaps after figures. Let columns
% end where their text ends instead.
\raggedbottom
% LaTeX's defaults allow at most 70 % of a column for floats at its top and 30 %
% at its foot, and accept float-only pages half empty. Let floats take more of a
% column, and fill a float-only page to 80 % before it is used.
\renewcommand{\topfraction}{0.9}
\renewcommand{\bottomfraction}{0.8}
\renewcommand{\textfraction}{0.07}
\renewcommand{\floatpagefraction}{0.8}
\renewcommand{\dbltopfraction}{0.9}
\renewcommand{\dblfloatpagefraction}{0.8}
\setcounter{topnumber}{3}
\setcounter{bottomnumber}{3}
\setcounter{totalnumber}{5}
\setcounter{dbltopnumber}{2}
"""

WHY = ("I cannot compile the abstract here, so this is the likely cause from the source, not a look at the PDF. "
       "1. \\flushbottom. ExtendedAbstract.tex uses \\documentclass[...,twocolumn]{article}, and in two-column mode the article class switches on \\flushbottom: "
       "every column is stretched to end at the same height, and when a figure leaves a column short, the stretch goes into the space around the floats and between paragraphs. "
       "That is the blank space after figures. \\raggedbottom lets a column end where its text ends. "
       "2. The float limits. The preamble keeps LaTeX's defaults: floats may take at most 70 % of the top and 30 % of the foot of a column, at most 3 per column, "
       "and a page of floats alone is accepted when only half full (\\floatpagefraction = 0.5). "
       "With the abstract's eleven figures and four tables, LaTeX often cannot fit a figure where it is cited and either defers it or builds a half-empty float page. "
       "The new values let a column carry more float and require a float page to be 80 % full. "
       "The preamble already loads float but sets none of these. "
       "No figure, text or placement option ([!htbp]) changes. "
       "If gaps remain after this, they come from a specific float. Tell me which figure, or send a screenshot of the page, and I will look at that one.")

R23 = dict(
    id="R23", title="23. Blank space after figures",
    ask="After some figures there is just blank space. How can we fix that?",
    items=[dict(id="AE-1", where="ExtendedAbstract.tex preamble, after \\usepackage{float}",
                title="\\raggedbottom and looser float limits",
                why=WHY, rec="Add the block to the preamble as shown.",
                edits=[("EAPLACEHOLDER", OLD, NEW)])])

block = ("\nR23 = " + repr(R23).replace("'EAPLACEHOLDER'", "EMAIN") + "\n"
         + "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22, R23]\n")
o = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22]\n"
assert s.count(o) == 1
open(p, "w", encoding="utf-8").write(s.replace(o, block))
print("added R23")
