# Statistics and Probability

A desktop application for descriptive statistics and data visualization, built with Python and Tkinter. The interface and the PDF report are in Persian.

## Features

### Data input

- **Manual entry:** type or paste numbers separated by spaces or commas (`,` or `،`).
- **File import:** load CSV (UTF-8 or Windows-1256) or Excel (`.xlsx`, `.xls`) files.
- **Random data:** choose the number of values (default 50) and a distribution.

| Distribution | Parameters |
|---|---|
| Discrete uniform | Lower and upper bound (integers) |
| Continuous uniform | Lower and upper bound |
| Normal (default) | Mean and standard deviation |
| Exponential | Rate (λ) |
| Poisson | Mean (λ) |
| Binomial | Number of trials (n) and success probability (p) |

At least two valid numeric values are required.

### Grouping file data

For files with more than one column, a dialog lets you choose up to four category columns and any number of value columns. At least one category or value column is required.

- **With categories:** values are summed for each category, or rows are counted if no value column is selected. The statistics are then calculated on these category totals.
- **Without categories:** the numbers in all selected value columns are combined into one dataset.

### Analysis

| Section | Contents |
|---|---|
| Descriptive indicators | Count, minimum, maximum, mean, median, mode, 5% trimmed mean, frequency table (absolute, relative and cumulative) |
| Dispersion and position | Population and sample variance, standard deviation and coefficient of variation; range, IQR, quartiles, deciles |
| Distribution shape | Skewness, kurtosis, excess kurtosis, a short interpretation, histogram with normal curve |
| Visualization | 21 chart types |

### Charts

**Basic charts:** bar, pie, histogram with normal curve, box plot, stem-and-leaf, density (KDE), frequency polygon, radar, scatter matrix, grouped scatter, area, line, dot and bubble.

**Additional analyses:**

| Chart | What it shows | Data used |
|---|---|---|
| Regression & LOWESS | Linear (OLS) fit with R², and a smoothed local trend | First two numeric columns; otherwise values in observation order |
| Correlation heatmap | Pearson correlation between columns | File data with at least two numeric columns (up to eight) |
| Moving averages | Rolling, expanding and exponentially weighted means | Values in row order |
| ECDF | Empirical cumulative distribution | The analyzed dataset |
| Histogram modes | Percent, density and cumulative percent histograms | The analyzed dataset |
| Aggregations | Count, sum, mean, minimum and maximum per group (up to six) | Groups from the first category column (largest totals first), or each numeric column; needs at least two groups |
| 2D density | Heatmap and KDE contour of two variables | First two numeric columns; otherwise values in observation order |

Hover over a chart in the application to see the values under the pointer.

- The scatter matrix needs file data with at least two numeric value columns selected, and shows up to the first four.
- With grouped data, the bar chart shows the 15 largest categories and the pie chart the 10 largest; the rest are combined into one "other" item.
- The pie chart is not drawn for grouped data with negative totals.

### PDF report

Export a PDF report containing a cover page, central indicators, the frequency table, dispersion indicators, quartiles, deciles, the distribution shape analysis and all charts, each with an explanation box beside it.

For datasets with more than 30 values, the frequency table is grouped into classes (3 to 15, based on Sturges' rule).

PDF export requires `arabic-reshaper` and `python-bidi`.

## Requirements

- Python 3.10 or newer, with Tkinter
- Windows is recommended (the display scaling, window maximizing and PDF font lookup are designed for it)

## Installation

```bash
git clone <repository-url>
cd <repository-folder>
pip install numpy pandas "matplotlib>=3.10" pillow reportlab openpyxl xlrd seaborn arabic-reshaper python-bidi
```

| Package | Used for |
|---|---|
| `numpy`, `pandas` | Calculations and file reading |
| `matplotlib` | Charts |
| `pillow` | Rounded interface elements |
| `reportlab` | PDF export |
| `openpyxl`, `xlrd` | `.xlsx` and `.xls` files |
| `seaborn` | Density (KDE) and 2D density contour charts |
| `arabic-reshaper`, `python-bidi` | Persian text in the PDF report and charts |

### Fonts (optional)

For the best appearance, use the [Vazirmatn](https://github.com/rastikerdar/vazirmatn) font. Place these files in a `fonts` folder next to `Statistics.py`; on Windows no installation is needed:

```
fonts/
├── Vazirmatn-Regular.ttf
└── Vazirmatn-Bold.ttf
```

Without them, the interface uses an installed Vazirmatn, Vazir, Segoe UI or Tahoma font. The PDF report uses `fonts/Vazirmatn-Regular.ttf`, then Tahoma, Arial or Calibri from Windows; if none is found, you are asked to choose a `.ttf` file.

## Usage

```bash
python Statistics.py
```

1. Choose an input method on the home screen.
2. Enter, load or generate your data.
3. Click **«بارگذاری و تحلیل داده‌ها»** (Load and analyze).
4. Browse the result tabs, or click **«دانلود گزارش PDF»** (Download PDF report).

### Keyboard shortcuts

| Key | Action |
|---|---|
| `Ctrl + Enter` | Analyze the data on the input screen |
| `Enter` | Analyze, from the random data fields |
| `Ctrl + A / C / V / X / Z` | Select all, copy, paste, cut, undo in text fields (also with a Persian keyboard layout) |
| `Esc` | Go back |

The manual entry box also has a right-click menu, and scrollable pages can be dragged on touch screens.