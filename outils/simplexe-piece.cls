\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{simplexe-piece}[2026/11/18 Pieces ecrites, non signees]
\LoadClass[10pt,a4paper]{article}

\def\simplexe@auteur{}   % les pièces ne sont pas signées : ni nom en page de titre, ni auteur dans les métadonnées
\def\simplexe@oeuvre{}
\def\simplexe@soustitre{}
\def\simplexe@numero{}
\def\simplexe@piece{}
\def\simplexe@preuves{}
\newcommand{\auteur}[1]{\gdef\simplexe@auteur{#1}}
\newcommand{\oeuvre}[2]{\gdef\simplexe@oeuvre{#1}\gdef\simplexe@soustitre{#2}}
\newcommand{\piece}[2]{\gdef\simplexe@numero{#1}\gdef\simplexe@piece{#2}}
\newcommand{\depotpreuves}[1]{\gdef\simplexe@preuves{#1}}

\RequirePackage{polyglossia}
\setmainlanguage[autospacing=false]{french}
\providecommand{\ier}{\textsuperscript{er}}

\RequirePackage{fontspec}
\def\simplexe@ebg@options{Ligatures=TeX, Numbers=Proportional,
  UprightFont=*-Regular, ItalicFont=*-Italic,
  BoldFont=*-SemiBold, BoldItalicFont=*-SemiBoldItalic, Extension=.ttf}
\def\simplexe@setebg#1{\edef\simplexe@tmp{\noexpand\setmainfont{EBGaramond}[\simplexe@ebg@options, Path=#1]}\simplexe@tmp}
\ifdefined\simplexefonts \simplexe@setebg{\simplexefonts}\else
\IfFileExists{fonts/EBGaramond-Regular.ttf}{\simplexe@setebg{fonts/}}{%
  \IfFileExists{../fonts/EBGaramond-Regular.ttf}{\simplexe@setebg{../fonts/}}{%
    \setmainfont{EB Garamond}[Ligatures=TeX, Numbers=Proportional]}}\fi
\setmonofont{Latin Modern Mono}[Scale=0.88]
\renewcommand{\normalsize}{\fontsize{10pt}{12pt}\selectfont}
\renewcommand{\small}{\fontsize{9pt}{10.8pt}\selectfont}
\renewcommand{\footnotesize}{\fontsize{8.5pt}{10.2pt}\selectfont}
\normalsize
\RequirePackage{microtype}
\newcommand{\espace}[1]{{\addfontfeature{LetterSpace=14}#1}}

\RequirePackage[a4paper,textwidth=14cm,textheight=23cm,top=3cm,headsep=1cm,footskip=1.2cm]{geometry}
\setlength{\parindent}{1.2em}
\setlength{\parskip}{0pt}
\setlength{\emergencystretch}{1.5em}

\RequirePackage{titlesec}
\titleformat{\section}{\normalfont\large}{}{0pt}{}
\titlespacing*{\section}{0pt}{2.2\baselineskip}{0.8\baselineskip}
\titleformat{\subsection}{\normalfont\itshape}{}{0pt}{}
\titlespacing*{\subsection}{0pt}{1.4\baselineskip}{0.4\baselineskip}

\RequirePackage{enumitem}
\setlist{nosep,leftmargin=1.4em,topsep=0.4\baselineskip}
\setlist[itemize]{label=\textendash}

\RequirePackage{booktabs,longtable,array}
\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}
\newcolumntype{C}[1]{>{\centering\arraybackslash}p{#1}}

\RequirePackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\renewcommand{\headrulewidth}{0pt}
\fancyhead[C]{\footnotesize\itshape\simplexe@oeuvre\,—\,\simplexe@piece}
\fancyfoot[C]{\footnotesize\thepage}
\fancypagestyle{plain}{\fancyhf{}\fancyfoot[C]{\footnotesize\thepage}}

\RequirePackage{xcolor}
\definecolor{lien}{HTML}{3A3A5A}
\RequirePackage[hidelinks]{hyperref}
\hypersetup{colorlinks=true,linkcolor=black,urlcolor=lien}
\RequirePackage{xurl}
\AtBeginDocument{\hypersetup{pdfauthor={\simplexe@auteur},
  pdftitle={\simplexe@oeuvre\space—\space\ifx\simplexe@numero\@empty\else\simplexe@numero.\space\fi\simplexe@piece},
  pdfcreator={}, pdfproducer={}}}

\newcommand{\fichier}[1]{\nolinkurl{#1}}
\newcommand{\param}[1]{\nolinkurl{#1}}
\newcommand{\preuve}[2]{\href{\simplexe@preuves #1}{#2}}
\newcommand{\etabli}{\unskip\nobreak\enspace{\small\itshape(établi)}}
\newcommand{\aremplir}[1]{{\color{gray}\itshape[#1]}}
\newcommand{\deduit}{\unskip\nobreak\enspace{\small\itshape(déduit)}}

\newcommand{\pagedetitre}{%
  \thispagestyle{plain}%
  \begin{center}
    \ifx\simplexe@auteur\@empty\else
      {\footnotesize\espace{\MakeUppercase{\simplexe@auteur}}}\par
      \vspace{1.6\baselineskip}
    \fi
    {\Large\simplexe@oeuvre}\par
    \ifx\simplexe@soustitre\@empty\else
      \vspace{0.2\baselineskip}{\itshape\simplexe@soustitre}\par
    \fi
    \vspace{1.6\baselineskip}
    \ifx\simplexe@numero\@empty\else
      {\footnotesize\espace{\simplexe@numero}}\par\vspace{0.3\baselineskip}
    \fi
    {\large\simplexe@piece}\par
  \end{center}
  \vspace{2\baselineskip}%
}
\endinput
