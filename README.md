# Statistics and Probability

A desktop application for descriptive statistics and data visualization, built with Python and Tkinter. 

## Features

### Data input

- **Manual entry:** type or paste values separated by spaces, commas (`,` or `،`) or new lines. Numbers give a numeric analysis; text values give a qualitative (frequency) analysis. Numbers and text cannot be mixed.
- **File import:** load CSV (UTF-8 or Windows-1256) or Excel (`.xlsx`, `.xls`) files. Only the first Excel sheet is read. Persian and Arabic digits and thousands separators are recognized.
- **Random data:** choose the number of values (default 50) and a distribution.

| Distribution | Parameters |
|---|---|
| Discrete uniform | Lower and upper bound (integers) |
| Continuous uniform | Lower and upper bound |
| Normal (default) | Mean and standard deviation |
| Exponential | Rate (λ) |
| Poisson | Mean (λ) |
| Binomial | Number of trials (n) and success probability (p) |

At least two valid values are required.

> **Note:** in a numeric file column, entries that are not numbers (such as `absent` or `15/5`) are skipped without a warning. Check your data before relying on the results.

### Grouping file data

A dialog lets you choose up to four category columns and any number of value columns. At least one category or value column is required.

- **Separate value columns:** each selected column is analyzed on its own. Switch between them on the results screen.
- **Several category columns:** their values are combined into one category (`A / B`).
- **Sum or mean:** each category shows the sum of its values, or their mean if the mean switch is on. With no value column, rows are counted.
- **Statistics on grouped data:** central, dispersion and shape indicators and distribution charts are calculated from the category values (sums or means), not from the individual rows.
- **Mean mode table:** category, row count, mean, relative frequency, cumulative frequency and cumulative relative frequency. The row count is the number of rows in the category. The frequency columns are calculated from the means: each mean divided by the sum of all means.

### Analysis

| Section | Contents |
|---|---|
| Descriptive indicators | Count, minimum, maximum, mean, median, mode, 5% trimmed mean, frequency or category table |
| Dispersion and position | Population and sample variance, standard deviation and coefficient of variation; range, IQR, quartiles, deciles |
| Distribution shape | Skewness, kurtosis, excess kurtosis, a short interpretation, histogram with normal curve |
| Visualization | 21 chart types |

Qualitative data shows the number of observations, number of categories, mode and frequency table only.

### Charts

The visualization tab shows one default chart (histogram for continuous data, otherwise bar chart). Add others from the chart selection menu.

**Basic charts:** bar, pie, histogram with normal curve, box plot, stem-and-leaf, density (KDE), frequency polygon, radar, scatter matrix, grouped scatter, area, line, dot and bubble.

**Additional analyses:**

| Chart | What it shows |
|---|---|
| Regression & LOWESS | Linear (OLS) fit with R², and a smoothed local trend |
| Correlation heatmap | Pearson correlation between up to eight numeric columns |
| Moving averages | Rolling, expanding and exponentially weighted means |
| ECDF | Empirical cumulative distribution |
| Histogram modes | Percent, density and cumulative percent histograms |
| Aggregations | Count, sum, mean, minimum and maximum per group (up to six) |
| 2D density | Heatmap and KDE contour of two variables |

Qualitative data supports bar, pie, dot, line, area and radar charts (radar needs at least three categories). Hover over a chart to see the values under the pointer.

- With grouped data, the bar chart shows the 15 largest categories and the pie chart the 10 largest; the rest are combined into one "other" item. Date categories are shown in time order, and the bar chart keeps all of them.
- The pie chart is not drawn for negative totals.

### PDF report

The report contains a cover page, central indicators, the frequency or category table, dispersion indicators, quartiles, deciles, distribution shape analysis, and the default chart plus the charts you selected, each with an explanation box. Qualitative reports contain only the summary, frequency table and charts.

When several value columns are analyzed, you can export one of them or all of them (one PDF file per column).

For ungrouped datasets with more than 30 values, the frequency table is grouped into classes (3 to 15, based on Sturges' rule).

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