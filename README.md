# Statistics and Probability

A desktop application for descriptive statistics and data visualization, built with Python.

## Features

### Data input

- **Manual entry:** type or paste numbers separated by spaces or commas.
- **File import:** load CSV (UTF-8 or Windows-1256) or Excel files.
- **Random data:** generate integers by choosing the count and range.

At least two valid numeric values are required.

### Grouping file data

For files with more than one column, you can choose up to four category columns and one or more value columns. Values are summed for each category, or rows are counted if no value column is selected. The statistics are then calculated on these category totals.

### Analysis

| Section | Contents |
|---|---|
| Descriptive indicators | Count, minimum, maximum, mean, median, mode, 5% trimmed mean, frequency table |
| Dispersion and position | Population and sample variance, standard deviation and coefficient of variation; range, IQR, quartiles, deciles |
| Distribution shape | Skewness, kurtosis, excess kurtosis, a short interpretation, histogram with normal curve |
| Visualization | 13 chart types |

### Charts

Bar, pie, histogram with normal curve, box plot, density (KDE), frequency polygon, radar, scatter matrix, grouped scatter, area, line, dot and bubble.

The scatter matrix needs a file with at least two numeric columns.

### PDF report

Export the results, tables, and charts as a PDF report. For datasets with more than 30 values, a frequency table is provided in a categorized (grouped) format.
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
| `seaborn` | Density (KDE) chart |
| `arabic-reshaper`, `python-bidi` | Persian text in the PDF report and charts |

For the best appearance, install the [Vazirmatn](https://github.com/rastikerdar/vazirmatn) font (optional).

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
| `Esc` | Go back |