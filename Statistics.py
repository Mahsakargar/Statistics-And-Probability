import os
import re
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("TkAgg")

import matplotlib.pyplot as plt
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import tkinter.font as tkfont
from PIL import Image as PILImage, ImageDraw, ImageTk

from matplotlib.figure import Figure
from matplotlib import font_manager
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import tempfile
from functools import lru_cache
from datetime import date, datetime
from xml.sax.saxutils import escape

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
except ImportError:
    arabic_reshaper = None
    get_display = None

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    PageBreak
)


BG = "#F3F5FD"
TXT = "#101A4F"
MUTED = "#5B6485"
BLUE = "#1D5FD1"
VIOLET = "#4F46E5"
LINE = "#E1E5F4"
RED = "#D92D20"
GREEN = "#10B981"
ORANGE = "#B54708"
WHITE = "#FFFFFF"
PALE = "#E9ECFA"

FONT = "Tahoma"

def enable_hd():
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
        hdc = ctypes.windll.user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)
        ctypes.windll.user32.ReleaseDC(0, hdc)
        return dpi / 96
    except Exception:
        return 1.0


SCALE = enable_hd()


def px(value):
    return int(round(value * SCALE))


FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
SOURCE = ""


def load_fonts():
    for name in ("Vazirmatn-Regular.ttf", "Vazirmatn-Bold.ttf"):
        path = os.path.join(FONT_DIR, name)
        if not os.path.isfile(path):
            continue
        font_manager.fontManager.addfont(path)
        matplotlib.rcParams["font.family"] = ["Vazirmatn", "DejaVu Sans"]
        if os.name == "nt":
            import ctypes
            ctypes.windll.gdi32.AddFontResourceExW(path, 0x10, 0)


def pick_font():
    global FONT
    installed = set(tkfont.families())
    for name in ("Vazirmatn", "Vazir", "Segoe UI", "Tahoma"):
        if name in installed:
            FONT = name
            return


def shade(color):
    if color.upper() == WHITE:
        return PALE
    parts = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{int(c * 0.86):02X}" for c in parts)


PIE = [
    "#1D5FD1", "#4F46E5", "#0EA5E9", "#10B981",
    "#F59E0B", "#EF4444", "#8B5CF6", "#EC4899",
    "#14B8A6", "#84CC16", "#F97316", "#64748B"
]


CHARTS = [
    ("bar", "نمودار میله‌ای (Bar Chart)"),
    ("pie", "نمودار دایره‌ای (Pie Chart)"),
    ("hist", "هیستوگرام و منحنی نرمال (Histogram)"),
    ("box", "نمودار جعبه‌ای (Box Plot)"),
    ("stem", "نمودار شاخه و برگ (Stem-and-Leaf Plot)"),
    ("kde", "منحنی چگالی (Density Curve, KDE)"),
    ("poly", "چندضلعی فراوانی (Frequency Polygon)"),
    ("spider", "نمودار راداری (Radar Chart)"),
    ("matrix", "ماتریس پراکنش (Scatter Matrix)"),
    ("scatter", "نمودار پراکنش گروهی (Grouped Scatter Plot)"),
    ("area", "نمودار مساحتی (Area Chart)"),
    ("line", "نمودار خطی (Line Chart)"),
    ("dot", "نمودار نقطه‌ای (Dot Plot)"),
    ("bubble", "نمودار حبابی (Bubble Chart)")
]

CHART_GUIDANCE = {
    "bar": "مناسب داده‌های کیفی و گسسته؛ برای مقایسه فراوانی دسته‌ها یا مقادیر مجزا.",
    "pie": "مناسب داده‌های کیفی یا گسسته با تعداد دسته‌های کم؛ برای نمایش سهم هر دسته از کل.",
    "hist": "مناسب داده‌های کمی پیوسته؛ برای نمایش شکل توزیع و فراوانی بازه‌ها.",
    "box": "مناسب داده‌های کمی؛ برای نمایش میانه، چارک‌ها، پراکندگی و داده‌های پرت.",
    "stem": "مناسب داده‌های کمی گسسته یا مجموعه‌های کوچک؛ برای نمایش مقادیر و فراوانی آن‌ها.",
    "kde": "مناسب داده‌های کمی پیوسته؛ برای نمایش برآورد نرم چگالی توزیع.",
    "poly": "مناسب داده‌های کمی، به‌ویژه داده‌های گروه‌بندی‌شده؛ برای نمایش روند فراوانی طبقات.",
    "spider": "مناسب مقایسه چند شاخص کمی یا چند بُعد برای یک/چند گروه؛ نه داده خام کیفی.",
    "matrix": "مناسب چند متغیر کمی؛ برای بررسی الگوها و روابط دوتایی بین متغیرها.",
    "scatter": "مناسب دو متغیر کمی؛ برای بررسی رابطه و همبستگی بین آن‌ها.",
    "area": "مناسب داده‌های کمی دارای ترتیب، معمولاً سری زمانی؛ برای نمایش تغییرات تجمعی.",
    "line": "مناسب داده‌های کمی مرتب‌شده یا سری زمانی؛ برای نمایش روند تغییرات.",
    "dot": "مناسب داده‌های کمی گسسته یا نمونه‌های کوچک؛ برای نمایش تک‌تک مشاهدات.",
    "bubble": "مناسب سه متغیر کمی؛ دو متغیر با محورهای افقی/عمودی و متغیر سوم با اندازه حباب."
}



class ScrollableFrame(tk.Frame):

    def __init__(self, parent, bg=BG):
        super().__init__(parent, bg=bg)

        self.canvas = tk.Canvas(
            self,
            bg=bg,
            highlightthickness=0
        )

        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview
        )

        self.inner = tk.Frame(
            self.canvas,
            bg=bg
        )

        self.window = self.canvas.create_window(
            (0, 0),
            window=self.inner,
            anchor="nw"
        )

        self.canvas.configure(
            yscrollcommand=self.scrollbar.set
        )

        self.canvas.pack(
            side="right",
            fill="both",
            expand=True
        )

        self.scrollbar.pack(
            side="left",
            fill="y"
        )

        self.inner.bind(
            "<Configure>",
            self.update_scroll
        )

        self.canvas.bind(
            "<Configure>",
            self.update_width
        )

        self.canvas.bind(
            "<Enter>",
            self.bind_mouse
        )

        self.canvas.bind(
            "<Leave>",
            self.unbind_mouse
        )

    def update_scroll(self, event=None):
        self.canvas.configure(
            scrollregion=self.canvas.bbox("all")
        )

    def update_width(self, event):
        self.canvas.itemconfigure(
            self.window,
            width=event.width
        )

    def bind_mouse(self, event):
        self.canvas.bind_all(
            "<MouseWheel>",
            self.mouse_scroll
        )

    def unbind_mouse(self, event):
        self.canvas.unbind_all(
            "<MouseWheel>"
        )

    def mouse_scroll(self, event):
        if event.delta:
            self.canvas.yview_scroll(
                int(-event.delta / 120),
                "units"
            )

        return "break"


DISTRIBUTIONS = {
    "یکنواخت گسسته": ("حد پایین:", "0", "حد بالا:", "100"),
    "یکنواخت پیوسته": ("حد پایین:", "0", "حد بالا:", "1"),
    "نرمال": ("میانگین:", "0", "انحراف معیار:", "1"),
    "نمایی": ("نرخ (λ):", "1", None, ""),
    "پواسون": ("میانگین (λ):", "4", None, ""),
    "دوجمله‌ای": ("تعداد آزمایش (n):", "10", "احتمال موفقیت (p):", "0.5"),
}


def vr(count, name, a, b=None):
    if count < 2:
        raise ValueError("تعداد داده‌ها باید حداقل ۲ باشد.")
    if not np.isfinite(a) or (b is not None and not np.isfinite(b)):
        raise ValueError("پارامترها باید عدد معتبر باشند.")
    rng = np.random.default_rng()
    if name.startswith("یکنواخت"):
        if a > b:
            raise ValueError("حد پایین نباید از حد بالا بیشتر باشد.")
        if name == "یکنواخت پیوسته":
            return rng.uniform(a, b, count)
        if a != int(a) or b != int(b):
            raise ValueError("حدود توزیع گسسته باید عدد صحیح باشند.")
        return rng.integers(int(a), int(b) + 1, count)
    if name == "نرمال":
        if b <= 0:
            raise ValueError("انحراف معیار باید مثبت باشد.")
        return rng.normal(a, b, count)
    if name == "دوجمله‌ای":
        if a < 1 or a != int(a) or not 0 <= b <= 1:
            raise ValueError("n باید صحیح و مثبت و p بین ۰ و ۱ باشد.")
        return rng.binomial(int(a), b, count)
    if a <= 0:
        raise ValueError("پارامتر λ باید مثبت باشد.")
    return rng.exponential(1 / a, count) if name == "نمایی" else rng.poisson(a, count)


DISCRETE_DISTRIBUTIONS = ("یکنواخت گسسته", "پواسون", "دوجمله‌ای")


def detect_type(values):
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    return "گسسته" if np.all(values == np.round(values)) else "پیوسته"


def vk(values_text):

    values_text = values_text.replace(",", " ").replace("،", " ").replace("−", "-")

    try:
        values = np.array(
            [float(x) for x in values_text.split()],
            dtype=float
        )

    except ValueError:
        raise ValueError(
            "لطفاً فقط عدد وارد کنید و اعداد را با فاصله یا ویرگول جدا کنید."
        )

    if len(values) == 0:
        raise ValueError(
            "حداقل یک عدد وارد کنید."
        )

    # این شرط جلوی ورود مقدارهایی مثل NaN و بی‌نهایت را می‌گیره
    if not np.all(np.isfinite(values)):
        raise ValueError(
            "مقادیر NaN و Inf مجاز نیستند. لطفاً داده‌ها را اصلاح کنید."
        )

    return values


def vk_qualitative(values_text):
    values = [
        item.strip()
        for item in re.split(r"[,،;؛\s]+", values_text)
        if item.strip()
    ]
    def is_number(item):
        try:
            float(item.replace("−", "-"))
            return True
        except ValueError:
            return False

    words = [item for item in values if not is_number(item)]
    if words and len(words) < len(values):
        raise ValueError(
            "عدد و متن با هم وارد شده‌اند. این موارد عدد نیستند: " + "، ".join(words[:5])
        )
    if values and not words:
        raise ValueError("مقادیر NaN و Inf مجاز نیستند.")

    values = [item.translate(str.maketrans("يك", "یک")) for item in values]

    if not values:
        raise ValueError("حداقل دو مقدار کیفی وارد کنید.")
    if len(values) < 2:
        raise ValueError(
            "برای ورود داده‌های کیفی، حداقل دو مشاهده وارد کنید؛ "
            "مقادیر را با فاصله، ویرگول یا خط جدید جدا کنید."
        )
    return values


FILE_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫٬", "01234567890123456789.,")
ARABIC_LETTERS = str.maketrans("يك", "یک")


def clean_cell(value):
    if isinstance(value, (date, datetime)):
        if pd.isna(value):
            return None
        text = value.isoformat(sep=" ") if isinstance(value, datetime) else value.isoformat()
        return text.removesuffix(" 00:00:00")

    if not isinstance(value, str):
        return value

    text = value.translate(FILE_DIGITS).replace("−", "-")
    text = re.sub("[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", text).strip()

    if re.fullmatch(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?", text):
        text = text.replace(",", "")

    if re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)", text):
        return float(text) if "." in text else int(text)

    return value.translate(ARABIC_LETTERS).strip()


def vf(file_path):

    if not file_path:
        raise ValueError(
            "ابتدا یک فایل انتخاب کنید."
        )

    if not os.path.isfile(file_path):
        raise ValueError(
            "فایل انتخاب‌شده پیدا نشد."
        )

    if file_path.lower().endswith(".csv"):

        try:
            table = pd.read_csv(
                file_path,
                encoding="utf-8-sig"
            )

        except UnicodeDecodeError:
            table = pd.read_csv(
                file_path,
                encoding="cp1256"
            )

    elif file_path.lower().endswith((".xlsx", ".xls")):

        try:
            table = pd.read_excel(file_path)

        except ImportError:
            raise ValueError(
                "کتابخانه موردنیاز برای خواندن این فایل Excel نصب نیست."
            )

    else:
        raise ValueError(
            "فرمت فایل پشتیبانی نمی‌شود."
        )

    table.columns = [str(column) for column in table.columns]

    for column in table.columns:
        if not pd.api.types.is_numeric_dtype(table[column]):
            table[column] = pd.Series(
                [clean_cell(value) for value in table[column]],
                index=table.index, dtype=object
            )

    numeric_columns = {}

    for column in table.columns:

        # مقادیر هر ستون رو عددی می‌کنیم؛ موارد غیرعددی به NaN تبدیل میشون
        converted = pd.to_numeric(
            table[column],
            errors="coerce"
        )

        valid = converted.dropna()

        if len(valid) > 0:
            numeric_columns[str(column)] = valid.to_numpy(dtype=float)

    return table, numeric_columns


def is_row_number(name, column):
    if str(name).strip().lower() in ("شماره", "ردیف", "#", "no", "id", "index", "row") or str(name).startswith("Unnamed"):
        return True
    values = pd.to_numeric(column, errors="coerce")
    return bool(
        len(values) > 2 and values.notna().all()
        and values.iloc[0] in (0, 1) and (values.diff().iloc[1:] == 1).all()
    )


def default_columns(table, names):
    categories = [
        column for column in table.columns
        if pd.to_numeric(table[column], errors="coerce").notna().mean() < 0.5
        and table[column].notna().any()
    ][:1]
    values = [
        name for name in names
        if name not in categories and not is_row_number(name, table[name])
    ]
    return categories, values or [n for n in names if n not in categories]


def choose_columns(parent, table, names):
    columns = list(table.columns)
    default_groups, default_values = default_columns(table, names)

    dialog = tk.Toplevel(parent, bg=BG)
    dialog.withdraw()
    dialog.title("تنظیم دسته‌بندی")
    dialog.resizable(False, False)
    dialog.transient(parent)

    style = ttk.Style(dialog)
    style.configure(
        "Group.TCombobox",
        fieldbackground=WHITE,
        background=PALE,
        foreground=TXT,
        bordercolor=LINE,
        lightcolor=LINE,
        darkcolor=LINE,
        arrowcolor=TXT,
        padding=px(6)
    )
    style.map(
        "Group.TCombobox",
        fieldbackground=[("readonly", WHITE)],
        selectbackground=[("readonly", WHITE)],
        selectforeground=[("readonly", TXT)]
    )
    dialog.option_add("*TCombobox*Listbox.font", (FONT, 12))
    dialog.option_add("*TCombobox*Listbox.selectBackground", VIOLET)

    body = tk.Frame(dialog, bg=BG, padx=px(22), pady=px(18))
    body.pack(fill="both", expand=True)

    tk.Label(
        body, text="تنظیم دسته‌بندی", font=(FONT, 18, "bold"), bg=BG, fg=TXT
    ).pack(anchor="e")

    tk.Label(
        body,
        text="ستون‌های دسته و مقدار را مشخص کنید.",
        font=(FONT, 12),
        bg=BG,
        fg=MUTED
    ).pack(anchor="e", pady=(0, px(12)))

    cards = tk.Frame(body, bg=BG)
    cards.pack(fill="both", expand=True)

    def card(title):
        frame = tk.Frame(
            cards,
            bg=WHITE,
            highlightbackground=LINE,
            highlightthickness=1,
            padx=px(16),
            pady=px(14)
        )
        frame.pack(side="right", fill="both", expand=True, padx=px(6))
        tk.Label(
            frame, text=title, font=(FONT, 13, "bold"), bg=WHITE, fg=TXT
        ).pack(anchor="e", pady=(0, px(8)))
        return frame

    group_card = card("دسته‌بندی‌ها")
    value_card = card("ستون‌های مقدار")

    stepper = tk.Frame(group_card, bg=WHITE)
    stepper.pack(anchor="e")

    tk.Label(
        stepper, text="تعداد دسته‌بندی:", font=(FONT, 12), bg=WHITE, fg=MUTED
    ).pack(side="right", padx=px(6))

    maximum = min(4, len(columns))
    state = {"count": 0}
    boxes = []

    number = tk.Label(
        stepper, text="0", width=3, font=(FONT, 14, "bold"), bg=WHITE, fg=TXT
    )

    holder = tk.Frame(group_card, bg=WHITE)

    def set_count(value):
        value = max(0, min(maximum, value))

        while len(boxes) < value:
            row = tk.Frame(holder, bg=WHITE)
            tk.Label(
                row,
                text=f"دسته {len(boxes) + 1}:",
                font=(FONT, 12),
                bg=WHITE,
                fg=TXT
            ).pack(side="right", padx=(px(8), 0))
            box = ttk.Combobox(
                row,
                values=columns,
                state="readonly",
                justify="right",
                style="Group.TCombobox",
                font=(FONT, 12),
                width=20
            )
            box.current(len(boxes))
            box.pack(side="right")
            boxes.append((row, box))

        for index, (row, _) in enumerate(boxes):
            if index < value:
                row.pack(anchor="e", pady=px(4))
            else:
                row.pack_forget()

        state["count"] = value
        number.configure(text=str(value))

    def step_button(text, change):
        return make_button(
            stepper,
            text,
            PALE,
            lambda: set_count(state["count"] + change),
            width=36,
            height=36,
            text_color=TXT
        )

    step_button("+", 1).pack(side="right")
    number.pack(side="right")
    step_button("−", -1).pack(side="right")
    holder.pack(fill="x", pady=(px(8), 0))

    listbox = tk.Listbox(
        value_card,
        selectmode="multiple",
        height=6,
        width=24,
        font=(FONT, 12),
        bg=WHITE,
        fg=TXT,
        selectbackground=VIOLET,
        selectforeground=WHITE,
        relief="flat",
        highlightthickness=0,
        justify="right",
        activestyle="none",
        exportselection=False
    )
    scrollbar = ttk.Scrollbar(value_card, orient="vertical", command=listbox.yview)
    listbox.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="left", fill="y")
    listbox.pack(side="right", fill="both", expand=True)

    for name in names:
        listbox.insert("end", name)

    result = []

    def confirm():
        groups = list(dict.fromkeys(
            box.get() for _, box in boxes[:state["count"]]
        ))

        if len(groups) != state["count"]:
            messagebox.showwarning(
                "تنظیم دسته‌بندی",
                "هر دسته باید یک ستون متفاوت باشد.",
                parent=dialog
            )
            return

        selected = [
            names[i] for i in listbox.curselection()
            if names[i] not in groups
        ]

        if not selected and not groups:
            messagebox.showwarning(
                "تنظیم دسته‌بندی",
                "حداقل یک دسته یا ستون مقدار مشخص کنید.",
                parent=dialog
            )
            return

        result.append((groups, selected))
        dialog.destroy()

    buttons = tk.Frame(body, bg=BG)
    buttons.pack(pady=(px(16), 0))

    make_button(
        buttons, "تأیید", VIOLET, confirm, width=160, height=44
    ).pack(side="right", padx=px(6))

    make_button(
        buttons,
        "انصراف",
        WHITE,
        dialog.destroy,
        width=120,
        height=44,
        text_color=MUTED,
        border=LINE
    ).pack(side="right", padx=px(6))

    set_count(len(default_groups))

    if default_groups:
        boxes[0][1].current(columns.index(default_groups[0]))

    for i, name in enumerate(names):
        if name in default_values:
            listbox.selection_set(i)

    for frame in (group_card, value_card):
        round_corners(frame)

    dialog.bind("<Return>", lambda e: confirm())
    dialog.bind("<Escape>", lambda e: dialog.destroy())

    dialog.update_idletasks()
    width = dialog.winfo_reqwidth()
    height = dialog.winfo_reqheight() + px(100)
    x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - height) // 2
    dialog.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")

    dialog.deiconify()
    dialog.wait_visibility()
    dialog.grab_set()
    dialog.focus_set()
    parent.wait_window(dialog)

    return result[0] if result else None


def tf(data):

    values, fa = np.unique(
        data,
        return_counts=True
    )

    fr = fa / len(data)

    return (
        values,
        fa,
        fr,
        np.cumsum(fa),
        np.cumsum(fr)
    )


def mk(data):

    data = np.asarray(
        data,
        dtype=float
    )

    if len(data) == 0:
        raise ValueError(
            "مجموعه داده خالی است."
        )

    if use_classes(data):
        classes = classes_of(data)
        counts = classes["counts"]
        n = counts.sum()
        cut = int(n * 0.05)
        kept = np.diff(np.clip(np.r_[0, np.cumsum(counts)], cut, n - cut))

        return (
            classes["lower"].min(),
            classes["upper"].max(),
            class_mean(classes),
            class_quantile(classes, 0.5),
            class_mode(classes),
            class_mean(classes, kept)
        )

    min1 = np.min(data)
    max1 = np.max(data)

    mean1 = np.mean(data)
    median1 = np.median(data)

    values, counts = np.unique(
        data,
        return_counts=True
    )

    max_count = np.max(counts)

    # اگه بیشترین تعداد تکرار برابر یک باشه هیچ مقداری مد نیست
    if max_count == 1 or (len(values) > 1 and np.all(counts == max_count)):
        mode1 = "مد نداریم"

    else:
        mode1 = values[
            counts == max_count
        ]

    sorted_data = np.sort(data)

    # پنج درصد داده‌های ابتدا انتها حذف می‌شون تا میانگین تعدیل‌شده به دست بیاد
    k = int(
        int(len(data) * 0.05)
    )

    if k > 0 and len(data) > 2 * k:
        trimmed = sorted_data[k:-k]

    else:
        trimmed = sorted_data

    trimmed_mean = np.mean(trimmed)

    return (
        min1,
        max1,
        mean1,
        median1,
        mode1,
        trimmed_mean
    )


def vp(data):

    data = np.asarray(
        data,
        dtype=float
    )

    if len(data) == 0:
        raise ValueError(
            "مجموعه داده خالی است."
        )

    if use_classes(data):
        classes = classes_of(data)
        counts, mid = classes["counts"], classes["mid"]
        n = counts.sum()
        mean1 = class_mean(classes)
        total = np.sum(counts * (mid - mean1) ** 2)
        var1, var2 = total / n, total / (n - 1)
        range1 = classes["upper"].max() - classes["lower"].min()
        q1 = class_quantile(classes, 0.25)
        q3 = class_quantile(classes, 0.75)

    else:
        var1 = np.var(data, ddof=0)
        var2 = np.var(data, ddof=1) if len(data) > 1 else None
        range1 = np.max(data) - np.min(data)
        q1, q3 = np.percentile(data, [25, 75], method="linear")
        mean1 = np.mean(data)

    std1 = np.sqrt(var1)
    std2 = np.sqrt(var2) if var2 is not None else None
    iqr = q3 - q1

    if mean1 != 0:

        cv1 = (
            std1 / abs(mean1) * 100
        )

        cv2 = (
            std2 / abs(mean1) * 100
            if std2 is not None
            else None
        )

    else:
        cv1 = None
        cv2 = None

    return (
        var1,
        var2,
        std1,
        std2,
        range1,
        q1,
        q3,
        iqr,
        cv1,
        cv2
    )


def mp(data):

    # دهک‌ها در نقاط 10، 20، ...، 90 درصد قرار دارن
    points = np.r_[0.25, 0.5, 0.75, np.arange(1, 10) / 10]

    if use_classes(data):
        classes = classes_of(data)
        values = np.array([class_quantile(classes, p) for p in points])
    else:
        values = np.percentile(data, points * 100, method="linear")

    return values[0], values[1], values[2], values[3:]


def sh(data):

    data = np.asarray(
        data,
        dtype=float
    )

    if np.ptp(data) == 0:
        return None

    if use_classes(data):
        classes = classes_of(data)
        points, weights = classes["mid"], classes["counts"]
    else:
        points, weights = data, np.ones(len(data))

    mean1 = np.average(points, weights=weights)
    std1 = np.sqrt(np.average((points - mean1) ** 2, weights=weights))

    if std1 == 0:
        return None

    # اول داده‌ها رو استاندارد می‌کنیم تا محاسبه چولگی و کشیدگی راحت تر باشه
    standardized = (points - mean1) / std1

    skewness = np.average(standardized ** 3, weights=weights)
    kurtosis = np.average(standardized ** 4, weights=weights)

    excess = kurtosis - 3

    return (
        skewness,
        kurtosis,
        excess
    )


def describe_shape(data):

    shape = sh(data)

    if shape is None:
        return None

    skew, kurt, excess = shape

    if skew > 0:
        side = "راست (مثبت)"
    elif skew < 0:
        side = "چپ (منفی)"
    else:
        side = "بدون چولگی"

    if abs(skew) < 0.5:
        strength = "ناچیز"
    elif abs(skew) < 1:
        strength = "متوسط"
    else:
        strength = "شدید"

    if skew == 0:
        sk_text = "توزیع بدون چولگی است."
    else:
        sk_text = (
            f"جهت چولگی: {side} | "
            f"شدت چولگی: {strength}"
        )

    if excess > 0.5:
        ku_text = "کشیدگی بیشتر از توزیع نرمال است."

    elif excess < -0.5:
        ku_text = "کشیدگی کمتر از توزیع نرمال است."

    else:
        ku_text = "کشیدگی نزدیک به توزیع نرمال است."

    normal = (
        abs(skew) < 0.5
        and abs(excess) < 1
    )

    if normal:
        result = (
            "توزیع از نظر چولگی و کشیدگی "
            "تقریباً مشابه توزیع نرمال است."
        )

    else:
        descriptions = []

        if abs(skew) >= 0.5:
            descriptions.append(
                f"توزیع دارای چولگی به سمت {side} است."
            )

        else:
            descriptions.append(
                "چولگی توزیع ناچیز و شکل آن تقریباً متقارن است."
            )

        if excess > 0.5:
            descriptions.append(
                "کشیدگی توزیع بیشتر از نرمال است."
            )

        result = " ".join(descriptions)

    return (
        skew,
        kurt,
        excess,
        sk_text,
        ku_text,
        result,
        normal
    )


@lru_cache(maxsize=256)
def round_image(width, height, radius, color, line=None, outside=None):
    k = 4
    image = PILImage.new("RGBA", (width * k, height * k), outside or (0, 0, 0, 0))
    ImageDraw.Draw(image).rounded_rectangle(
        (0, 0, width * k - 1, height * k - 1),
        radius=radius * k,
        fill=color,
        outline=line,
        width=max(1, px(1)) * k if line else 0
    )
    return image.resize((width, height), PILImage.LANCZOS)


def rounded_rect(cv, x1, y1, x2, y2, r, color, tag=""):
    size = (int(x2 - x1), int(y2 - y1))
    normal = ImageTk.PhotoImage(round_image(*size, r, color), master=cv)
    item = cv.create_image(x1, y1, image=normal, anchor="nw", tags=tag)
    if not hasattr(cv, "_images"):
        cv._images = []
        cv._faces = {}
    cv._images.append(normal)
    if "face" in tag:
        hover = ImageTk.PhotoImage(round_image(*size, r, shade(color)), master=cv)
        cv._faces[item] = (normal, hover)
    return item


def hex_color(widget, color):
    return "#" + "".join(f"{c >> 8:02X}" for c in widget.winfo_rgb(color))


def round_corners(widget, radius=14, inside=None, line=LINE):
    r = px(radius)
    inside = inside or str(widget.cget("bg"))
    outside = str(widget.master.cget("bg"))
    inside, outside, line = (
        hex_color(widget, c) for c in (inside, outside, line)
    )
    full = round_image(2 * r, 2 * r, r, inside, line, outside)
    if not hasattr(widget, "_corners"):
        widget._corners = [
            tk.Label(widget, bd=0, padx=0, pady=0, highlightthickness=0)
            for _ in range(4)
        ]
    spots = [(0, 0, "nw"), (1, 0, "ne"), (0, 1, "sw"), (1, 1, "se")]
    for label, (x, y, anchor) in zip(widget._corners, spots):
        part = full.crop((x * r, y * r, (x + 1) * r, (y + 1) * r))
        label.image = ImageTk.PhotoImage(part, master=widget)
        label.configure(image=label.image)
        label.place(relx=x, rely=y, anchor=anchor, bordermode="outside")
        label.lift()


def make_clickable(cv, cmd):
    def hover(index, cursor):
        for item, images in cv._faces.items():
            cv.itemconfigure(item, image=images[index])
        cv.config(cursor=cursor)

    cv.tag_bind("btn", "<Button-1>", lambda e: cmd())
    cv.tag_bind("btn", "<Enter>", lambda e: hover(1, "hand2"))
    cv.tag_bind("btn", "<Leave>", lambda e: hover(0, ""))


def make_button(parent, text, color, cmd, width=230, height=48,
                text_color="white", border=None):
    w, h = px(width), px(height)
    cv = tk.Canvas(parent, width=w, height=h, bg=parent.cget("bg"),
                   highlightthickness=0)
    if border:
        rounded_rect(cv, 0, 0, w, h, px(14), border, "btn")
        b = px(2)
        rounded_rect(cv, b, b, w - b, h - b, px(13), color, ("btn", "face"))
    else:
        rounded_rect(cv, 0, 0, w, h, px(14), color, ("btn", "face"))
    cv.create_text(w / 2, h / 2, text=text, font=(FONT, 13, "bold"),
                   fill=text_color, tags="btn")
    make_clickable(cv, cmd)
    return cv


def type_selector(parent, variable):
    bg = parent.cget("bg")
    box = tk.Frame(parent, bg=bg)
    tk.Label(
        box, text="نوع داده:", font=(FONT, 13, "bold"), bg=bg, fg=TXT
    ).pack(side="right", padx=(0, px(10)))
    holder = tk.Frame(box, bg=bg)
    holder.pack(side="right")

    def draw():
        for w in holder.winfo_children():
            w.destroy()
        for title, value in (("تشخیص خودکار", ""), ("کیفی", "کیفی"), ("گسسته", "گسسته"), ("پیوسته", "پیوسته")):
            active = variable.get() == value
            make_button(
                holder, title, VIOLET if active else WHITE,
                lambda v=value: choose(v), width=130, height=40,
                text_color=WHITE if active else MUTED,
                border=None if active else LINE
            ).pack(side="right", padx=px(4))

    def choose(value):
        variable.set(value)
        box.after_idle(draw)

    draw()
    return box


def make_card(parent, title, sub, btn_text, color, cmd):
    cv = tk.Canvas(parent, width=px(340), height=px(250), bg=BG,
                   highlightthickness=0)
    cv.pack(side="left", padx=px(12))
    rounded_rect(cv, 0, 0, px(340), px(250), px(25), LINE)
    rounded_rect(cv, 1, 1, px(340) - 1, px(250) - 1, px(24), WHITE)
    cv.create_text(px(170), px(65), text=title, font=(FONT, 17, "bold"), fill=TXT)
    cv.create_text(px(170), px(110), text=sub, font=(FONT, 11), fill=MUTED,
                   width=px(300), justify="center")
    rounded_rect(cv, px(55), px(160), px(285), px(208), px(14), color,
                 ("btn", "face"))
    cv.create_text(px(170), px(184), text=btn_text, font=(FONT, 13, "bold"),
                   fill=WHITE, tags="btn")
    make_clickable(cv, cmd)
    return cv


def value_box(parent, name, value):
    box = tk.Frame(parent, bg=WHITE, highlightbackground=LINE,
                   highlightthickness=1)
    for text, font, fg, pad in (
        (name, (FONT, 11), MUTED, (px(12), px(2))),
        (value, (FONT, 17, "bold"), TXT, (0, px(12))),
    ):
        tk.Label(box, text=text, font=font, bg=WHITE, fg=fg,
                 wraplength=px(190), justify="center").pack(pady=pad)
    round_corners(box)
    return box


def box_grid(parent, items, cols):

    grid = tk.Frame(
        parent,
        bg=BG
    )

    for i in range(cols):

        grid.columnconfigure(
            i,
            weight=1,
            uniform="c"
        )

    for i, (name, value) in enumerate(items):

        r = i // cols
        c = cols - 1 - i % cols

        value_box(
            grid,
            name,
            value
        ).grid(
            row=r,
            column=c,
            sticky="ew",
            padx=5,
            pady=5
        )

    return grid


def heading(parent, text):

    tk.Label(
        parent,
        text=text,
        font=(FONT, 17, "bold"),
        bg=BG,
        fg=TXT
    ).pack(
        anchor="e",
        pady=(15, 5)
    )


def note(parent, text, color=MUTED):
    tk.Label(parent, text=text, font=(FONT, 12), bg=BG, fg=color,
             wraplength=px(900), justify="right").pack(anchor="e", pady=(3, 0))


def new_holder(parent, padx=25):

    f = tk.Frame(
        parent,
        bg=BG
    )

    f.pack(
        fill="both",
        expand=True,
        padx=padx,
        pady=10
    )

    return f


# آماده کردن عددها برای نمایش؛ مقادیر نامعتبر و None هم کنترل میشند
def fmt(value):

    if value is None:
        return "قابل محاسبه نیست"

    if isinstance(value, str):
        return value

    value = float(value)

    if not np.isfinite(value):
        return "قابل محاسبه نیست"

    if abs(value) < 1e-12:
        return "0"

    if value.is_integer():
        return str(int(value))

    if abs(value) < 0.01:
        return f"{value:.3g}"

    return f"{value:.2f}"


def mode_text(mode):

    if isinstance(mode, str):
        return mode

    return "، ".join(
        fmt(x) for x in mode
    )


GROUPS = None
RAW = None
CLASSES = None
DATA_TYPE = ""
DATA_KIND = "گسسته"
CHOSEN_CHARTS = set()
NO_GROUP = "بدون دسته‌بندی"
TABLE = None
EXTRA_CHARTS = ("spider", "matrix", "scatter", "area", "line", "dot", "bubble")


DATASETS = []
ACTIVE = 0


def activate(index):
    global ACTIVE, GROUPS, TABLE, SOURCE, DATA_TYPE, DATA_KIND, RAW, CLASSES
    item = DATASETS[index]
    ACTIVE = index
    GROUPS = item["groups"]
    TABLE = item["table"]
    SOURCE = item["source"]
    RAW = item.get("raw")
    CLASSES = item.get("classes")
    DATA_KIND = item["kind"]
    DATA_TYPE = f"نوع داده: {DATA_KIND}"
    return item["data"]


def chart_text(value):
    major, minor = matplotlib.__version__.split(".")[:2]

    if (int(major), int(minor)) >= (3, 11):
        text = re.sub(r"(?<!\w)-(?=\d)", "\u200e-", str(value))
        return "\u200f" + text if re.search("[\u0600-\u06FF]", text) else text

    return rtl(value)


def is_date_names(names):
    return len(names) > 0 and all(
        re.match(r"\d{4}[-/]\d{1,2}[-/]\d{1,2}", str(name)) for name in names
    )


def date_key(name):
    return [int(part) for part in re.findall(r"\d+", str(name))]


def group_order(names, totals):
    if is_date_names(names):
        return np.array(sorted(range(len(names)), key=lambda i: date_key(names[i])), dtype=int)
    return np.argsort(-np.asarray(totals), kind="stable")


def thin_labels(labels):
    step = max(1, -(-len(labels) // 20))
    return [label if i % step == 0 else "" for i, label in enumerate(labels)]


def group_totals(table, categories, value_columns):
    keys = [table[column].astype("string").str.strip().str.translate(ARABIC_LETTERS)
            for column in categories]

    if value_columns:
        numbers = table[value_columns].apply(pd.to_numeric, errors="coerce")
        amounts = numbers.sum(axis=1, min_count=1)
    else:
        amounts = pd.Series(1, index=table.index)

    valid = amounts.notna()

    for key in keys:
        valid &= key.notna() & (key != "").fillna(False)

    grouped = amounts[valid].groupby([key[valid] for key in keys])
    totals = grouped.sum()

    if len(keys) == 1:
        totals = totals.sort_values(ascending=False)

    values = totals.to_numpy(dtype=float)

    if not np.all(np.isfinite(values)):
        raise ValueError(
            "مقدار هر دسته باید عددی معتبر باشد."
        )

    names = [
        " / ".join(map(str, name)) if isinstance(name, tuple) else str(name)
        for name in totals.index
    ]

    if is_date_names(names):
        order = group_order(names, values)
        names = [names[i] for i in order]
        values = values[order]

    return names, values


def decimal_places(data):
    data = np.asarray(data, dtype=float)

    for digits in range(7):
        scaled = data * 10 ** digits
        if np.all(np.abs(scaled - np.round(scaled)) < 1e-6):
            return digits

    return 4


def class_labels(data, bounds=None, chart=False):
    classes = sturges(data)
    digits = classes["digits"]

    def text(value):
        return f"{value + 0.0:.{digits}f}"

    labels = [
        text(a) if a == b else f"{text(a)} تا {text(b)}"
        for a, b in zip(classes["lower"], classes["upper"])
    ]

    return [chart_text(t) for t in labels] if chart else labels


GROUP_LIMIT = 30


def stat_data(data):
    return data if RAW is None or GROUPS is not None else RAW


RAW_KINDS = ("hist", "box", "kde", "poly", "stem", "ecdf", "histmodes", "bubble")


def is_grouped(data):
    return GROUPS is None and use_classes(data)


def hist_edges(data):
    if len(data) > GROUP_LIMIT:
        return np.asarray(make_classes(data)[0], dtype=float)
    return np.histogram_bin_edges(data, bins="auto")


def class_rows(data):
    classes = classes_of(data)
    counts = classes["counts"]
    grouped_by_user = is_category_data(data)
    labels = classes["names"] if grouped_by_user else class_labels(data)
    running = np.cumsum(counts)
    n = len(data)

    return [
        (
            labels[i],
            int(counts[i]),
            *((fmt(classes["lower"][i]), fmt(classes["upper"][i])) if grouped_by_user else ()),
            fmt(classes["mid"][i]),
            f"{counts[i] / n:.3f}",
            int(running[i]),
            f"{running[i] / n:.3f}"
        )
        for i in range(len(counts))
    ]


def class_table(data):
    blank = ("—",) * (3 if is_category_data(data) else 1)
    total = ("مجموع", len(data), *blank, "1.000", "—", "—")
    return class_rows(data) + [total]


CLASS_HEADERS = ("طبقه", "تعداد اعضا", "نقطه میانی", "فراوانی نسبی", "فراوانی تجمعی", "فراوانی نسبی تجمعی")


def table_rows(data):
    if is_grouped(data):
        return class_table(data)

    rows = frequency_rows(data)

    if GROUPS is None:
        total, share = len(data), "1.000"
    else:
        total = fmt(GROUPS[2].sum())
        share = "—" if np.any(GROUPS[2] < 0) else "1.000"

    return rows + [("مجموع", total, share, "—", "—")]


def is_numeric_grouped():
    return GROUPS is not None and RAW is not None and DATA_KIND != "کیفی"


def table_headers(data):
    if is_category_data(data):
        return (CLASSES["title"], "تعداد اعضا", "کمترین", "بیشترین", *CLASS_HEADERS[2:])
    if is_grouped(data):
        return CLASS_HEADERS
    first = GROUPS[0] if GROUPS else "مقدار"
    if is_numeric_grouped():
        return (first, "مجموع", "سهم از کل", "مجموع تجمعی", "سهم تجمعی")
    return (first, "فراوانی مطلق", "فراوانی نسبی", "فراوانی تجمعی", "فراوانی نسبی تجمعی")


def has_extra_classes(data):
    # وقتی جدول اصلی بر اساس دسته‌های فایل است و تعداد دسته‌ها از ۳۰ بیشتر است
    return GROUPS is not None and DATA_KIND != "کیفی" and use_classes(data)


def frequency_rows(data):

    if GROUPS is not None:
        _, names, totals = GROUPS
        total = totals.sum() or 1
        signed = np.any(totals < 0)
        running = np.cumsum(totals)

        return [
            (
                name,
                fmt(value),
                "—" if signed else f"{value / total:.3f}",
                fmt(acc),
                "—" if signed else f"{acc / total:.3f}"
            )
            for name, value, acc in zip(names, totals, running)
        ]

    values, fa, fr, fac, frc = tf(data)

    rows = []

    for i in range(len(values)):

        rows.append((
            fmt(values[i]),
            int(fa[i]),
            f"{fr[i]:.3f}",
            int(fac[i]),
            f"{frc[i]:.3f}"
        ))

    return rows


def sturges(data):
    """دسته‌بندی استرجز: مرز دسته‌ها، حد پایین و بالا، نقطه میانی و فراوانی"""

    data = np.asarray(data, dtype=float)
    n = len(data)
    lo, hi = data.min(), data.max()
    digits = decimal_places(data)
    unit = 10.0 ** -digits
    k = int(np.ceil(1 + np.log2(n)))
    steps = int(round((hi - lo) / unit)) + 1
    gap = unit

    if steps <= k:
        # تعداد مقدارها کم است؛ هر مقدار یک دسته
        lower = lo + unit * np.arange(steps)
        width = unit
    elif DATA_KIND == "گسسته":
        width = np.ceil(steps / k) * unit
        lower = lo + width * np.arange(int(np.ceil(steps * unit / width - 1e-9)))
    else:
        # داده پیوسته: حد بالای هر دسته همان حد پایین دسته بعد است
        width = np.ceil((hi - lo) / k / unit - 1e-6) * unit
        lower = lo + width * np.arange(int(np.ceil((hi - lo) / width - 1e-9)))
        gap = 0

    lower = np.round(lower, 10)
    upper = np.round(lower + width - gap, 10)
    # مرزهای واقعی برای درون‌یابی و رسم
    bounds = np.round(np.append(lower, lower[-1] + width) - gap / 2, 10)
    counts = np.histogram(data, bounds)[0]

    return {
        "bounds": bounds,
        "low": bounds[:-1],
        "high": bounds[1:],
        "lower": lower,
        "upper": upper,
        "mid": (lower + upper) / 2,
        "counts": counts,
        "digits": digits
    }


def make_classes(data):
    classes = sturges(data)
    return classes["bounds"], classes["counts"]


def category_classes(values, keys, title):
    """دسته‌بندی کاربر: کمترین و بیشترین عضو هر دسته، حد پایین و بالای آن است"""

    table = values.groupby(keys).agg(["min", "max", "count"])
    table["mid"] = (table["min"] + table["max"]) / 2
    # فراوانی تجمعی به ترتیب نقطه میانی حساب می‌شود
    table = table.sort_values(["mid", "min"], kind="stable")

    return {
        "title": title,
        "names": [str(name) for name in table.index],
        "lower": table["min"].to_numpy(dtype=float),
        "upper": table["max"].to_numpy(dtype=float),
        "low": table["min"].to_numpy(dtype=float),
        "high": table["max"].to_numpy(dtype=float),
        "mid": table["mid"].to_numpy(dtype=float),
        "counts": table["count"].to_numpy(),
        "data": values.to_numpy(dtype=float)
    }


def is_category_data(data):
    return CLASSES is not None and np.array_equal(np.asarray(data, dtype=float), CLASSES["data"])


def classes_of(data):
    return CLASSES if is_category_data(data) else sturges(data)


def use_classes(data):
    return len(data) > GROUP_LIMIT or is_category_data(data)


def class_quantile(classes, p):
    """چارک و دهک با فراوانی تجمعی و درون‌یابی خطی

    اگر بازه دسته‌ها روی هم نیفتد، همان فرمول L + (pn - F) / f * (U - L) است.
    اگر روی هم بیفتد، فراوانی تجمعی همه دسته‌ها در هر نقطه جمع می‌شود
    تا ترتیب چارک‌ها به هم نریزد.
    """
    low, high, counts = classes["low"], classes["high"], classes["counts"]

    if low.min() == high.max():
        return low[0]

    width = high - low
    xs, running = [], []

    for x in np.unique(np.r_[low, high]):
        share = np.clip((x - low) / np.where(width > 0, width, 1), 0, 1)

        # دسته‌ای که همه اعضایش برابرند، در همان نقطه یک پرش دارد
        for point in (x > low, x >= low):
            xs.append(x)
            running.append(np.sum(counts * np.where(width > 0, share, point)))

    target = p * counts.sum() - 1e-9
    j = int(np.searchsorted(running, target))

    if j == 0:
        return xs[0]

    part = (p * counts.sum() - running[j - 1]) / (running[j] - running[j - 1])
    return xs[j - 1] + min(part, 1) * (xs[j] - xs[j - 1])


def class_mean(classes, counts=None):
    counts = classes["counts"] if counts is None else counts
    return np.sum(counts * classes["mid"]) / np.sum(counts)


def class_mode(classes):
    counts, low, high = classes["counts"], classes["low"], classes["high"]

    if len(counts) == 1:
        return classes["mid"]

    top = counts.max()
    filled = counts[counts > 0]

    if len(filled) > 1 and np.all(filled == top):
        return "مد نداریم"

    padded = np.r_[0, counts, 0]
    modes = []

    for i in np.flatnonzero(counts == top):
        d1 = top - padded[i]
        d2 = top - padded[i + 2]
        share = d1 / (d1 + d2) if d1 + d2 else 0.5
        modes.append(low[i] + share * (high[i] - low[i]))

    return np.unique(np.round(modes, 10))


def make_categories(data):

    values, counts = np.unique(
        data,
        return_counts=True
    )

    if not is_grouped(data) and len(values) <= 10:
        return [
            fmt(v) for v in values
        ], counts

    # وقتی تعداد مقدارهای متفاوت زیاد باشن به جای تک تک اونها بازه می‌سازیم
    bounds, counts = make_classes(data)

    names = class_labels(data, bounds, chart=True)

    return names, counts


def series_points(data):
    if GROUPS is None:
        return [str(i + 1) for i in range(len(data))], np.asarray(data), "Observation"

    _, names, totals = GROUPS
    order = group_order(names, totals)
    if not is_date_names(names):
        order = order[:15]

    return [chart_text(names[i]) for i in order], totals[order], "Category"


def point_groups(index):
    if TABLE is not None and TABLE[1] is not None:
        labels = TABLE[1].loc[index].astype("string").fillna("-")
        common = labels.value_counts().index[:9]
        return labels.where(labels.isin(common), "سایر")

    return None


def draw_matrix(ax, frame):
    ax.axis("off")

    if frame is None or frame.shape[1] < 2 or len(frame.dropna()) < 2:
        ax.text(
            0.5, 0.5, "Select at least 2 numeric columns from a file",
            ha="center", va="center", transform=ax.transAxes
        )
        return

    frame = frame.iloc[:, :4].dropna()
    groups = point_groups(frame.index)
    colors_list = BLUE

    if groups is not None:
        codes = pd.factorize(groups)[0]
        colors_list = [PIE[c % len(PIE)] for c in codes]

    size = frame.shape[1]
    cell = 1 / size

    for row in range(size):
        for col in range(size):
            small = ax.inset_axes([
                col * cell + 0.03, 1 - (row + 1) * cell + 0.04,
                cell - 0.05, cell - 0.07
            ])

            if row == col:
                small.hist(frame.iloc[:, col], bins=hist_edges(frame.iloc[:, col].dropna()), color="#A9C1F5")
            else:
                small.scatter(
                    frame.iloc[:, col], frame.iloc[:, row],
                    s=10, c=colors_list, alpha=0.75
                )

            small.tick_params(labelsize=6, colors=MUTED)

            if row == size - 1:
                small.set_xlabel(chart_text(frame.columns[col]), fontsize=8)

            if col == 0:
                small.set_ylabel(chart_text(frame.columns[row]), fontsize=8)


def draw_spider(ax, data):
    if GROUPS is not None and len(GROUPS[1]) >= 3:
        labels, values, _ = series_points(data)
        labels, values = labels[:8], values[:8]
    else:
        labels = [f"D{i}" for i in range(1, 10)]
        values = mp(data)[3]

    values = np.asarray(values, dtype=float)
    low = min(0, values.min())
    span = (values.max() - low) or 1
    radius = (values - low) / span
    angles = np.pi / 2 - np.linspace(0, 2 * np.pi, len(values), endpoint=False)
    cos, sin = np.cos(angles), np.sin(angles)

    for level in (0.25, 0.5, 0.75, 1):
        ax.plot(
            np.append(cos, cos[0]) * level, np.append(sin, sin[0]) * level,
            color=LINE, linewidth=0.8
        )
        ax.text(0.02, level, fmt(low + span * level), fontsize=7, color=MUTED)

    for c, sn, label, value in zip(cos, sin, labels, values):
        ax.plot([0, c], [0, sn], color=LINE, linewidth=0.8)
        ax.text(
            c * 1.2, sn * 1.2, f"{label}\n{fmt(value)}",
            ha="center", va="center", fontsize=8, color=TXT
        )

    ax.fill(cos * radius, sin * radius, color=BLUE, alpha=0.25)
    ax.plot(
        np.append(cos * radius, cos[0] * radius[0]),
        np.append(sin * radius, sin[0] * radius[0]),
        color=BLUE, marker="o"
    )
    ax.set_xlim(-1.5, 1.5)
    ax.set_ylim(-1.45, 1.45)
    ax.set_aspect("equal")
    ax.axis("off")


def draw_extra(ax, kind, data):
    frame = TABLE[0] if TABLE is not None else None

    if kind == "matrix":
        draw_matrix(ax, frame)
        return

    if kind == "spider":
        draw_spider(ax, data)
        return

    if kind in ("line", "area") and GROUPS is None and frame is not None and frame.shape[1] >= 2:
        x = np.arange(1, len(frame) + 1)

        for i, column in enumerate(frame.columns):
            ax.plot(x, frame[column], color=PIE[i % len(PIE)], label=chart_text(column))

            if kind == "area":
                ax.fill_between(x, frame[column], color=PIE[i % len(PIE)], alpha=0.2)

        ax.legend(fontsize=8)
        ax.set_xlabel("Observation", fontsize=10)
        ax.set_ylabel("Value", fontsize=10)

    elif kind in ("line", "area"):
        labels, values, x_name = series_points(data)
        x = np.arange(len(values))
        ax.plot(x, values, color=BLUE, linewidth=1.8,
                marker="o" if len(values) <= 60 else None)

        if kind == "area":
            ax.fill_between(x, values, color=BLUE, alpha=0.25)

        if GROUPS is not None:
            ax.set_xticks(x)
            ax.set_xticklabels(thin_labels(labels), rotation=35, ha="right")

        ax.set_xlabel(x_name, fontsize=10)
        ax.set_ylabel("Value", fontsize=10)

    elif kind == "dot":
        if GROUPS is not None:
            labels, values, _ = series_points(data)
            y = np.arange(len(values))
            ax.hlines(y, 0, values, color=LINE)
            ax.plot(values, y, "o", color=BLUE, markersize=8)
            ax.set_yticks(y)
            ax.set_yticklabels(labels)
            ax.invert_yaxis()
            ax.set_xlabel("Value", fontsize=10)
        else:
            values = np.sort(data)

            if len(np.unique(values)) > 40:
                edges = np.histogram_bin_edges(values, bins=40)
                centers = (edges[:-1] + edges[1:]) / 2
                values = centers[np.clip(np.digitize(values, edges) - 1, 0, 39)]

            stack = pd.Series(values).groupby(values).cumcount() + 1
            ax.scatter(values, stack, color=BLUE, s=18)
            ax.set_xlabel("Values", fontsize=10)
            ax.set_ylabel("Count", fontsize=10)

    elif kind == "scatter":
        if frame is not None and frame.shape[1] >= 2:
            points = frame.iloc[:, :2].dropna()
            x, y = points.iloc[:, 0], points.iloc[:, 1]
            x_name, y_name = (chart_text(c) for c in points.columns)
        else:
            if frame is not None and frame.shape[1] == 1:
                y = frame.iloc[:, 0].dropna()
            else:
                y = pd.Series(data)

            x = pd.Series(np.arange(1, len(y) + 1), index=y.index)
            x_name, y_name = "Observation", "Value"

        groups = point_groups(y.index)

        if groups is None:
            edges = mp(y)[:3]
            groups = pd.Series(
                [f"Q{i + 1}" for i in np.searchsorted(edges, y)],
                index=y.index
            )

        for i, name in enumerate(pd.unique(groups)):
            mask = groups == name
            ax.scatter(
                x[mask], y[mask], s=24, color=PIE[i % len(PIE)],
                label=chart_text(name)
            )

        ax.legend(fontsize=7, ncol=2)

        def tip(event, x=np.asarray(x, dtype=float), y=np.asarray(y, dtype=float),
                labels=np.asarray(groups), x_name=x_name, y_name=y_name):
            i = nearest(ax, event, x, y)
            if i is None:
                return None
            return (f"Group: {chart_text(labels[i])}\n{x_name}: {x[i]:.4g}\n"
                    f"{y_name}: {y[i]:.4g}")

        ax.tip = tip
        ax.set_xlabel(x_name, fontsize=10)
        ax.set_ylabel(y_name, fontsize=10)

    elif kind == "bubble":
        if frame is not None and frame.shape[1] >= 2:
            points = frame.iloc[:, :3].dropna()
            x, y = points.iloc[:, 0], points.iloc[:, 1]
            weight = points.iloc[:, -1].abs()
            x_name, y_name = (chart_text(c) for c in points.columns[:2])
        else:
            x, y = np.unique(data, return_counts=True)
            weight = pd.Series(y)
            x_name, y_name = "Value", "Frequency"

        sizes = 30 + 500 * np.asarray(weight) / (np.max(weight) or 1)
        ax.scatter(x, y, s=sizes, color=BLUE, alpha=0.45, edgecolor=TXT)
        ax.margins(0.1)
        size_name = (chart_text(points.columns[-1]) if frame is not None and frame.shape[1] >= 2
                     else "Frequency")

        def tip(event, x=np.asarray(x, dtype=float), y=np.asarray(y, dtype=float),
                weight=np.asarray(weight, dtype=float), sizes=sizes):
            points_px = ax.transData.transform(np.column_stack([x, y]))
            distance = np.hypot(*(points_px - (event.x, event.y)).T)
            radius = np.sqrt(sizes) / 2 * ax.figure.dpi / 72
            inside = np.flatnonzero(distance <= radius)
            if not len(inside):
                return None
            i = inside[np.argmin(sizes[inside])]
            return (f"{x_name}: {x[i]:.4g}\n{y_name}: {y[i]:.4g}\n"
                    f"Size ({size_name}): {weight[i]:.4g}")

        ax.tip = tip
        ax.set_xlabel(x_name, fontsize=10)
        ax.set_ylabel(y_name, fontsize=10)

    ax.grid(alpha=0.16, linestyle="--", linewidth=0.7)
    ax.tick_params(labelsize=9, colors=MUTED)

    for spine in ax.spines.values():
        spine.set_color(LINE)


def draw_stem(ax, data):
    data = np.sort(data)
    span = np.ptp(data) or abs(data[0]) or 1
    power = int(np.floor(np.log10(span))) - 2

    if np.all(data == np.round(data)):
        power = max(power, 0)

    while True:
        unit = 10.0 ** power
        scaled = np.trunc(np.round(data / unit, 6)).astype(np.int64)
        index = np.where(
            data < 0,
            -(np.abs(scaled) // 10) - 1,
            np.abs(scaled) // 10
        )

        if index.max() - index.min() < 25:
            break

        power += 1

    rows = []

    for i in range(index.min(), index.max() + 1):
        leaves = "".join(str(abs(v) % 10) for v in scaled[index == i])
        stem = str(i) if i >= 0 else "-" + str(-i - 1)
        rows.append((stem, leaves))

    width = 40
    wrap = sum(max(1, -(-len(leaves) // width)) for _, leaves in rows) <= 30
    lines = []

    for stem, leaves in rows:
        if wrap:
            parts = [leaves[j:j + width] for j in range(0, len(leaves), width)] or [""]
        elif len(leaves) > width:
            parts = [f"{leaves[:width - 8]} (+{len(leaves) - width + 8})"]
        else:
            parts = [leaves]

        for n, part in enumerate(parts):
            lines.append(f"{stem if n == 0 else '':>5} | {part:<{width}}")

    example = scaled[-1]
    sign = "-" if data[-1] < 0 else ""
    key = (
        f"Key: {sign}{abs(example) // 10}|{abs(example) % 10}"
        f" = {sign}{abs(example) * unit:g}"
    )
    lines = [f"{'Stem':>5} | {'Leaf':<{width}}"] + lines + ["", key]

    step = 1 / len(lines)
    height = ax.figure.get_size_inches()[1] * 72 * 0.8
    size = min(10, height * step * 0.8)

    ax.axis("off")

    position = 0
    leaf_values = [None]
    for _, leaves in rows:
        values = data[position:position + len(leaves)]
        position += len(leaves)
        if wrap:
            leaf_values += [values[j:j + width] for j in range(0, max(len(values), 1), width)]
        else:
            leaf_values.append(values[:width - 8] if len(leaves) > width else values)

    for n, line in enumerate(lines):
        text = ax.text(
            0.05,
            1 - (n + 0.5) * step,
            line,
            family="monospace",
            fontsize=size,
            color=TXT,
            va="center",
            transform=ax.transAxes
        )
        if n < len(leaf_values):
            text.leaf_values = leaf_values[n]


def draw_pie_legend(ax, labels, values, pie_radius=1.0):
    values = np.asarray(values, dtype=float)
    labels = [str(label) for label in labels]

    valid = np.isfinite(values) & (values > 0)
    values = values[valid]
    labels = [label for label, keep in zip(labels, valid) if keep]

    if len(values) == 0 or values.sum() <= 0:
        message_axes(ax, "برای رسم نمودار دایره‌ای مقدار مثبت وجود ندارد")
        return

    palette = [PIE[i % len(PIE)] for i in range(len(values))]
    legend_font = 8 if len(values) <= 8 else 7 if len(values) <= 12 else 6

    wedges, _, percentage_texts = ax.pie(
        values,
        labels=None,
        colors=palette,
        autopct=lambda percent: f"{percent:.1f}%" if percent >= 4 else "",
        startangle=90,
        radius=0.82 * pie_radius,
        center=(-0.65, 0),
        pctdistance=0.68,
        textprops={
            "fontsize": legend_font + 1,
            "color": TXT,
            "weight": "bold"
        }
    )

    for wedge, label in zip(wedges, labels):
        wedge.set_label(chart_text(label))

    ax.set_xlim(-1.65, 1.80)
    ax.set_ylim(-1.10, 1.10)
    ax.set_aspect("equal")
    ax.set_axis_off()

    ax.legend(
        wedges,
        [chart_text(label) for label in labels],
        title=chart_text("طبقه / دسته"),
        loc="center left",
        bbox_to_anchor=(0.69, 0.50),
        bbox_transform=ax.transAxes,
        fontsize=legend_font,
        title_fontsize=legend_font,
        frameon=False,
        labelspacing=0.42,
        handlelength=1.05,
        handletextpad=0.55,
        borderaxespad=0.0
    )


def draw_charts(ax, kind, data, pie_radius=1.0):

    data = np.asarray(
        data,
        dtype=float
    )

    if kind in RAW_KINDS:
        data = stat_data(data)

    if not fits_data(kind):
        message_axes(ax, "این نمودار برای این داده کیفی تعریف نمی‌شود")
        ax.tip = lambda event: None
        return

    if kind in NEW_KINDS:
        draw_new(ax, kind, data)
        return

    if kind in EXTRA_CHARTS:
        draw_extra(ax, kind, data)
        return

    if kind == "stem":
        draw_stem(ax, data)
        return

    if GROUPS is not None and kind in ("bar", "pie"):
        _, names, totals = GROUPS
        dated = kind == "bar" and is_date_names(names)
        order = group_order(names, totals) if dated else np.argsort(-totals, kind="stable")
        names = [names[i] for i in order]
        all_totals, totals = totals, totals[order]
        limit = len(names) if dated else (15 if kind == "bar" else 10)
        labels = [chart_text(name) for name in names[:limit]]
        values = list(totals[:limit])

        if len(names) > limit:
            labels.append(chart_text("سایر"))
            values.append(all_totals[order[limit:]].sum())

        if kind == "bar":
            ax.bar(range(len(values)), values, color=BLUE, edgecolor=WHITE)
            ax.set_xticks(range(len(values)))
            ax.set_xticklabels(thin_labels(labels), rotation=35, ha="right")
            ax.tick_params(labelsize=9, colors=MUTED)
        elif min(values) < 0 or sum(values) == 0:
            ax.text(0.5, 0.5, chart_text("نمودار دایره‌ای برای مقادیر منفی تعریف نمی‌شود"),
                    ha="center", transform=ax.transAxes)
            ax.axis("off")
        else:
            names_shown = [str(name) for name in names[:limit]]
            if len(names) > limit:
                names_shown.append("سایر")
            draw_pie_legend(ax, names_shown, values, pie_radius)

        return

    if kind in ("bar", "pie") and is_category_data(data):

        names, counts = CLASSES["names"], CLASSES["counts"]

        if kind == "pie":
            draw_pie_legend(ax, names, counts, pie_radius)
            return

        ax.bar(range(len(counts)), counts, color=BLUE, edgecolor=WHITE)
        ax.set_xticks(range(len(counts)))
        ax.set_xticklabels(
            thin_labels([chart_text(n) for n in names]), rotation=35, ha="right"
        )
        ax.set_ylabel("Frequency", fontsize=10)

    elif kind == "bar":

        vals, counts = np.unique(
            data,
            return_counts=True
        )

        if is_grouped(data):

            bounds, counts = make_classes(data)
            bounds = np.asarray(bounds, dtype=float)
            centers = (bounds[:-1] + bounds[1:]) / 2

            ax.bar(
                centers,
                counts,
                width=np.diff(bounds),
                color=BLUE,
                edgecolor=WHITE
            )
            ax.set_xticks(centers)
            ax.set_xticklabels(
                class_labels(data, bounds, chart=True),
                rotation=45, ha="right"
            )

        elif len(vals) > 18:

            counts, edges = np.histogram(
                data,
                bins="auto"
            )

            centers = (
                edges[:-1] + edges[1:]
            ) / 2

            ax.bar(
                centers,
                counts,
                width=np.diff(edges),
                color=BLUE,
                edgecolor=WHITE
            )

        else:

            ax.bar(
                vals,
                counts,
                color=BLUE,
                edgecolor=WHITE
            )

        ax.set_ylabel(
            "Frequency",
            fontsize=10
        )

    elif kind == "pie":

        labels, counts = make_categories(data)
        if is_grouped(data) or len(np.unique(data)) > 10:
            bounds, counts = make_classes(data)
            labels = class_labels(data, bounds)

        draw_pie_legend(ax, labels, counts, pie_radius)

    elif kind == "hist":

        counts, edges, _ = ax.hist(
            data,
            bins=hist_edges(data),
            color="#A9C1F5",
            edgecolor=WHITE,
            alpha=0.9
        )

        if len(data) > GROUP_LIMIT:
            ax.set_xticks((edges[:-1] + edges[1:]) / 2)
            ax.set_xticklabels(
                class_labels(data, edges, chart=True),
                rotation=45, ha="right"
            )

        mean, median = mk(data)[2:4]
        std = vp(data)[2]

        ax.axvline(
            mean,
            color=RED,
            linestyle="--",
            label="Mean"
        )

        ax.axvline(
            median,
            color=GREEN,
            linestyle="-.",
            label="Median"
        )

        if std > 0:

            x = np.linspace(
                edges[0],
                edges[-1],
                200
            )

            # فرمول چگالی نرمال با میانگین و انحراف معیار داده‌های خودمون
            y = (
                1 / (std * np.sqrt(2 * np.pi))
                * np.exp(
                    -0.5 * ((x - mean) / std) ** 2
                )
            )

            # ارتفاع منحنی رو با مقیاس فراوانی هیستوگرام هماهنگ می‌کنیم
            bin_width = np.mean(
                np.diff(edges)
            )

            y *= (
                len(data) * bin_width
            )

            ax.plot(
                x,
                y,
                color=VIOLET,
                linewidth=2,
                label="Normal"
            )

        ax.legend(fontsize=9)

        ax.set_ylabel(
            "Frequency",
            fontsize=10
        )

    elif kind == "box":

        from matplotlib.lines import Line2D
        from matplotlib.patches import Patch

        q1, median, q3 = mp(data)[:3]
        reach = 1.5 * (q3 - q1)
        inside = data[(data >= q1 - reach) & (data <= q3 + reach)]

        ax.bxp(
            [{
                "q1": q1, "med": median, "q3": q3, "mean": mk(data)[2],
                "whislo": min(inside.min(), q1) if len(inside) else q1,
                "whishi": max(inside.max(), q3) if len(inside) else q3,
                "fliers": data[(data < q1 - reach) | (data > q3 + reach)]
            }],
            orientation="horizontal",
            patch_artist=True,
            showmeans=True,
            showfliers=True,
            boxprops={
                "facecolor": "#C7D6F8",
                "edgecolor": "#64748B"
            },
            medianprops={
                "color": RED,
                "linewidth": 2
            },
            meanprops={
                "marker": "D",
                "markerfacecolor": WHITE,
                "markeredgecolor": TXT,
                "markersize": 6
            },
            whiskerprops={
                "color": "#64748B",
                "linewidth": 1.2
            },
            capprops={
                "color": "#64748B",
                "linewidth": 1.2
            },
            flierprops={
                "marker": "o",
                "markerfacecolor": ORANGE,
                "markeredgecolor": ORANGE,
                "markersize": 4,
                "alpha": 0.8
            }
        )

        legend_items = [
            Patch(
                facecolor="#C7D6F8",
                edgecolor="#64748B",
                label="Q1–Q3"
            ),
            Line2D(
                [0], [0],
                color=RED,
                linewidth=2,
                label="Median"
            ),
            Line2D(
                [0], [0],
                marker="D",
                linestyle="None",
                markerfacecolor=WHITE,
                markeredgecolor=TXT,
                markersize=6,
                label="Mean"
            ),
            Line2D(
                [0], [0],
                color="#64748B",
                linewidth=1.2,
                label="Whiskers"
            ),
            Line2D(
                [0], [0],
                marker="o",
                linestyle="None",
                markerfacecolor=ORANGE,
                markeredgecolor=ORANGE,
                markersize=4,
                label="Outliers"
            )
        ]

        ax.legend(
            handles=legend_items,
            loc="upper right",
            ncol=2,
            fontsize=7,
            frameon=True,
            fancybox=True,
            framealpha=0.95,
            facecolor=WHITE,
            edgecolor=LINE,
            borderpad=0.6,
            labelspacing=0.4,
            handlelength=1.5,
            columnspacing=0.8
        )

        ax.set_xlabel(
            "Values",
            fontsize=10
        )

    elif kind == "kde":

        if len(np.unique(data)) < 2:

            ax.text(
                0.5,
                0.5,
                "Different values required",
                ha="center",
                va="center",
                transform=ax.transAxes
            )

        elif len(data) < 3:

            ax.text(
                0.5,
                0.5,
                "At least 3 observations required",
                ha="center",
                va="center",
                transform=ax.transAxes
            )

        else:

            try:

                import seaborn as sns

                sns.kdeplot(
                    x=data,
                    fill=True,
                    color="#A9C1F5",
                    linewidth=1.5,
                    ax=ax
                )

                ax.axvline(
                    mk(data)[2],
                    color=RED,
                    linestyle="--",
                    label="Mean"
                )

                ax.axvline(
                    mk(data)[3],
                    color=GREEN,
                    linestyle="-.",
                    label="Median"
                )

                ax.legend(fontsize=9)

            except Exception:

                ax.text(
                    0.5,
                    0.5,
                    "KDE cannot be displayed",
                    ha="center",
                    va="center",
                    transform=ax.transAxes
                )

    elif kind == "poly":

        counts, edges = np.histogram(
            data,
            bins=hist_edges(data)
        )

        # مرکز هر طبقه رو برای رسم چندضلعی فراوانی به دست میاریم
        centers = (
            edges[:-1] + edges[1:]
        ) / 2

        # دو نقطه با فراوانی صفر به ابتدا انتها اضافه می‌کنیم تا نمودار بسته بشه
        x = np.concatenate((
            [edges[0] - (centers[0] - edges[0])],
            centers,
            [edges[-1] + (edges[-1] - centers[-1])]
        ))

        y = np.concatenate((
            [0],
            counts,
            [0]
        ))

        ax.plot(
            x,
            y,
            marker="o",
            color=BLUE,
            linewidth=2
        )

        ax.fill_between(
            x,
            y,
            alpha=0.12,
            color=BLUE
        )

        ax.set_ylabel(
            "Frequency",
            fontsize=10
        )

    ax.grid(
        alpha=0.16,
        linestyle="--",
        linewidth=0.7
    )

    ax.tick_params(
        labelsize=9,
        colors=MUTED
    )

    for spine in ax.spines.values():
        spine.set_color(LINE)


def close_figures(widget):

    for child in widget.winfo_children():

        if hasattr(child, "_mpl_figure"):
            plt.close(
                child._mpl_figure
            )

        close_figures(child)


def tab_basic(parent, payload):

    data = payload["data"]
    if SOURCE:
        note(parent, SOURCE)
    note(parent, DATA_TYPE)

    hold = new_holder(parent)

    if DATA_KIND == "کیفی":
        labels, counts = GROUPS[1], GROUPS[2]
        max_count = np.max(counts)
        modes = [labels[i] for i, n in enumerate(counts) if n == max_count]
        heading(hold, "خلاصه داده‌های کیفی")
        box_grid(hold, [
            ("تعداد مشاهدات", str(int(np.sum(counts)))),
            ("تعداد دسته‌ها", str(len(labels))),
            ("مد", "، ".join(modes))
        ], 3).pack(fill="x")
        note(hold, "برای داده‌های کیفی، میانگین، میانه و شاخص‌های پراکندگی عددی تعریف نمی‌شوند؛ تحلیل بر اساس فراوانی دسته‌ها انجام می‌شود.")
    else:
        raw = stat_data(data)
        min1, max1, mean1, median1, mode1, trim = mk(raw)
        heading(hold, "کمترین و بیشترین مقدار")
        box_grid(hold, [
            ("تعداد داده‌ها" if GROUPS is None else "تعداد دسته‌ها", str(len(raw))),
            ("حد پایین گروه اول" if use_classes(raw) and CLASSES is None else "کمترین مقدار", fmt(min1)),
            ("حد بالای گروه آخر" if use_classes(raw) and CLASSES is None else "بیشترین مقدار", fmt(max1))
        ], 3).pack(fill="x")
        heading(hold, "شاخص‌های مرکزی روی مجموع هر دسته" if is_numeric_grouped() else "شاخص‌های مرکزی")
        box_grid(hold, [
            ("میانگین", fmt(mean1)), ("میانه", fmt(median1)),
            ("مد", mode_text(mode1)), ("میانگین تعدیل‌شده ۵٪", fmt(trim))
        ], 4).pack(fill="x")

    show_table(
        hold,
        "جدول مقدار دسته‌ها" if is_numeric_grouped() else "جدول فراوانی",
        table_headers(data),
        table_rows(data)
    )

    if has_extra_classes(data):
        show_table(hold, "جدول دسته‌بندی استرجز", CLASS_HEADERS, class_table(data))


def show_table(hold, title, headers, rows):

    heading(hold, title)
    border = tk.Frame(
        hold,
        bg=WHITE,
        highlightbackground=LINE,
        highlightthickness=1,
        padx=px(10),
        pady=px(10)
    )

    border.pack(
        fill="both",
        expand=True
    )

    names = tuple(reversed(headers))
    ids = ("rcf", "cf", "rf", "mid", "max", "min", "f", "v")[-len(names):]

    table = ttk.Treeview(
        border,
        columns=ids,
        show="headings",
        height=10
    )

    for i, name in zip(ids, names):

        table.heading(
            i,
            text=name
        )

        table.column(
            i,
            anchor="center",
            width=px(300) if GROUPS and i == "v" else px(105 if len(names) > 6 else 140)
        )

    sb = ttk.Scrollbar(
        border,
        orient="vertical",
        command=table.yview
    )

    table.configure(
        yscrollcommand=sb.set
    )

    sb.pack(
        side="left",
        fill="y"
    )

    table.pack(
        side="left",
        fill="both",
        expand=True
    )

    round_corners(border)

    for row in rows:

        table.insert(
            "",
            "end",
            values=(*reversed(row[1:]), f"\u200f{row[0]}\u200f")
        )

def tab_spread_position(parent, payload):

    data = stat_data(payload["data"])

    hold = new_holder(parent)
    if DATA_KIND == "کیفی":
        note(hold, "شاخص‌های پراکندگی و موقعیت عددی برای داده‌های کیفی قابل محاسبه نیستند. از جدول فراوانی و نمودار میله‌ای یا دایره‌ای استفاده کنید.")
        return

    (
        var1,
        var2,
        std1,
        std2,
        ran,
        q1,
        q3,
        iqr,
        cv1,
        cv2
    ) = vp(data)

    q1, q2, q3, deciles = mp(data)

    heading(
        hold,
        "شاخص‌های پراکندگی"
    )

    box_grid(
        hold,
        [
            ("واریانس جامعه", fmt(var1)),
            ("واریانس نمونه", fmt(var2)),
            ("انحراف معیار جامعه", fmt(std1)),
            ("انحراف معیار نمونه", fmt(std2)),
            ("دامنه تغییرات", fmt(ran)),
            ("دامنه میان‌چارکی", fmt(iqr)),
            (
                "ضریب تغییرات جامعه",
                fmt(cv1) + ("٪" if cv1 is not None else "")
            ),
            (
                "ضریب تغییرات نمونه",
                fmt(cv2) + ("٪" if cv2 is not None else "")
            )
        ],
        4
    ).pack(fill="x")

    heading(
        hold,
        "چارک‌ها"
    )

    box_grid(
        hold,
        [
            ("چارک اول (Q1)", fmt(q1)),
            ("چارک دوم (Q2)", fmt(q2)),
            ("چارک سوم (Q3)", fmt(q3))
        ],
        3
    ).pack(fill="x")

    heading(
        hold,
        "دهک‌ها"
    )

    items = []

    for i, value in enumerate(deciles):

        items.append((
            f"دهک {i + 1}",
            fmt(value)
        ))

    box_grid(
        hold,
        items,
        5
    ).pack(fill="x")


def tab_shape(parent, payload):

    data = stat_data(payload["data"])

    hold = new_holder(parent)
    if DATA_KIND == "کیفی":
        note(hold, "شاخص‌های چولگی و کشیدگی برای داده‌های کیفی تعریف نمی‌شوند.")
        return

    shape = describe_shape(data)

    heading(
        hold,
        "شاخص‌های شکل توزیع"
    )

    if shape is None:

        note(
            hold,
            "همه داده‌ها یا نقطه‌های میانی دسته‌ها برابرند؛ چولگی و کشیدگی قابل محاسبه نیست."
        )

        return

    (
        skew,
        kurt,
        excess,
        sk_text,
        ku_text,
        result,
        normal
    ) = shape

    box_grid(
        hold,
        [
            ("چولگی", fmt(skew)),
            ("کشیدگی", fmt(kurt)),
            ("کشیدگی اضافی", fmt(excess)),
            (
                "وضعیت توزیع",
                "تقریباً مشابه نرمال" if normal else "غیرنرمال"
            )
        ],
        4
    ).pack(fill="x")

    heading(
        hold,
        "تحلیل چولگی"
    )

    note(
        hold,
        sk_text,
        GREEN if abs(skew) < 0.5 else ORANGE
    )

    heading(
        hold,
        "نتیجه تحلیل"
    )

    tk.Label(
        hold,
        text=result,
        font=(FONT, 16, "bold"),
        bg=BG,
        fg=GREEN if normal else ORANGE,
        wraplength=900,
        justify="right"
    ).pack(
        anchor="e",
        pady=(5, 12)
    )

    heading(
        hold,
        "هیستوگرام و منحنی نرمال"
    )

    fig = Figure(
        figsize=(8, 3.2),
        dpi=90,
        facecolor=BG
    )

    ax = fig.add_subplot(111)

    draw_charts(
        ax,
        "hist",
        data
    )

    fig.tight_layout()

    canvas = FigureCanvasTkAgg(
        fig,
        master=hold
    )

    canvas.get_tk_widget()._mpl_figure = fig

    add_hover(fig, canvas, "hist", data)
    canvas.draw()

    canvas.get_tk_widget().pack(
        fill="both",
        expand=True,
        pady=5
    )


def hover_text(ax, event, kind, data):
    data = np.asarray(data, dtype=float)
    if kind in RAW_KINDS:
        data = stat_data(data)

    tip = getattr(ax, "tip", None)
    if tip is not None:
        return tip(event)
    if kind in NEW_KINDS:
        return None

    if kind == "box":
        for line in ax.lines:
            hit, info = line.contains(event)
            if hit and line.get_marker() == "o":
                return f"Outlier: {fmt(line.get_xdata()[info['ind'][0]])}"
        low, high, mean = mk(data)[:3]
        q1, median, q3 = mp(data)[:3]
        return (f"Min: {fmt(low)}\nQ1: {fmt(q1)}\nMedian: {fmt(median)}\n"
                f"Q3: {fmt(q3)}\nMax: {fmt(high)}\nMean: {fmt(mean)}")

    if kind == "spider":
        if GROUPS is not None and len(GROUPS[1]) >= 3:
            labels, values, _ = series_points(data)
        else:
            labels = [f"D{i}" for i in range(1, 10)]
            values = mp(data)[3]
        if not ax.lines:
            return None
        points = ax.transData.transform(ax.lines[-1].get_xydata()[:-1])
        distance = np.hypot(*(points - (event.x, event.y)).T)
        i = int(np.argmin(distance))
        return f"{labels[i]}\n{fmt(values[i])}" if distance[i] < 25 else None

    for text in ax.texts:
        values = getattr(text, "leaf_values", None)
        if values is not None and text.contains(event)[0]:
            box = text.get_window_extent()
            column = int((event.x - box.x0) / box.width * len(text.get_text())) - 8
            if 0 <= column < len(values):
                return f"Value: {fmt(values[column])}"

    def name(axis, value):
        for position, label in zip(axis.get_ticklocs(), axis.get_ticklabels()):
            if abs(position - value) < 1e-6 and label.get_text():
                return label.get_text()
        return f"{value:.4g}"

    for item in ax.collections:
        if item.__class__.__name__ == "PathCollection":
            hit, info = item.contains(event)
            if hit:
                x, y = item.get_offsets()[info["ind"][0]]
                return f"x: {name(ax.xaxis, x)}\ny: {name(ax.yaxis, y)}"

    for line in ax.lines:
        x = np.asarray(line.get_xdata(orig=False), dtype=float)
        y = np.asarray(line.get_ydata(orig=False), dtype=float)
        hit, info = line.contains(event)
        if not hit:
            continue
        label = line.get_label()
        if label in ("Mean", "Median"):
            return f"{label}: {x[0]:.4g}"
        i = int(np.argmin(np.abs(x - event.xdata)))
        prefix = "" if label.startswith("_") else label + "\n"
        return f"{prefix}x: {name(ax.xaxis, x[i])}\ny: {y[i]:.4g}"

    for patch in ax.patches:
        if not patch.contains(event)[0]:
            continue
        if hasattr(patch, "theta1"):
            share = (patch.theta2 - patch.theta1) / 360
            return f"{patch.get_label()}\n{share:.1%}"
        if hasattr(patch, "get_height"):
            left, width = patch.get_x(), patch.get_width()
            middle = left + width / 2
            height = patch.get_height()
            if kind in ("bar", "hist") and is_grouped(data):
                return f"{name(ax.xaxis, middle)}\nFrequency: {fmt(height)}"
            if kind == "bar" and (GROUPS is not None or len(np.unique(data)) <= 18):
                return f"{name(ax.xaxis, middle)}\n{fmt(height)}"
            return f"{left:.4g} – {left + width:.4g}\nFrequency: {fmt(height)}"

    if kind == "kde":
        for area in ax.collections:
            if area.contains(event)[0]:
                points = area.get_paths()[0].vertices
                near = np.abs(points[:, 0] - event.xdata)
                height = points[near <= near.min() + np.ptp(points[:, 0]) / 200, 1].max()
                return f"x: {event.xdata:.4g}\nDensity: {height:.4g}"
    return None


def add_hover(fig, canvas, kind, data):
    tip = fig.text(
        0, 0, "", transform=matplotlib.transforms.IdentityTransform(),
        fontsize=9, color=TXT, visible=False, zorder=100,
        bbox={"boxstyle": "round,pad=0.5", "fc": WHITE, "ec": BLUE}
    )
    tip.set_in_layout(False)

    def hide(event=None):
        if tip.get_visible():
            tip.set_visible(False)
            canvas.draw_idle()

    def move(event):
        text = None
        for main in fig.axes:
            for ax in [*main.child_axes, main]:
                if text is None and ax.bbox.contains(event.x, event.y):
                    event.inaxes = ax
                    event.xdata, event.ydata = ax.transData.inverted().transform((event.x, event.y))
                    text = hover_text(ax, event, kind, data)
        if not text:
            hide()
            return
        right = event.x > fig.bbox.width / 2
        top = event.y > fig.bbox.height / 2
        tip.set_ha("right" if right else "left")
        tip.set_va("top" if top else "bottom")
        tip.set_position((event.x + (-12 if right else 12), event.y + (-12 if top else 12)))
        tip.set_text(text)
        tip.set_visible(True)
        canvas.draw_idle()

    canvas.mpl_connect("motion_notify_event", move)
    canvas.mpl_connect("figure_leave_event", hide)


CHART_GUIDANCE.update({
    "regression": "برای رابطه دو متغیر کمی و روند آن‌ها.",
    "corr": "برای همبستگی چند متغیر کمی.",
    "moving": "برای هموار کردن روند داده‌های ترتیبی یا زمانی.",
    "ecdf": "برای نسبت تجمعی داده‌های کمی.",
    "histmodes": "برای مقایسه درصد، چگالی و درصد تجمعی داده پیوسته.",
    "agg": "برای مقایسه تعداد، جمع و میانگین دسته‌ها.",
    "density2d": "برای تراکم مشترک دو متغیر کمی.",
})

CHART_SUITS = {
    **dict.fromkeys(("bar", "pie"), "کیفی و گسسته"),
    **dict.fromkeys(("hist", "kde", "histmodes"), "پیوسته"),
    **dict.fromkeys(("box", "poly", "ecdf"), "کمّی"),
    **dict.fromkeys(("dot", "stem"), "گسسته / نمونه کوچک"),
    **dict.fromkeys(("line", "area", "moving"), "داده ترتیبی یا زمانی"),
    **dict.fromkeys(("matrix", "corr"), "چند متغیر کمی"),
    **dict.fromkeys(("scatter", "regression", "density2d"), "دو متغیر کمی"),
    "bubble": "سه متغیر کمی",
    "spider": "چند شاخص یا دسته",
    "agg": "دسته‌بندی",
}


def fits_data(kind):
    if DATA_KIND != "کیفی":
        return True
    if kind == "spider":
        return len(GROUPS[1]) >= 3
    return kind in ("bar", "pie", "dot", "line", "area")


def default_chart():
    return "hist" if DATA_KIND == "پیوسته" else "bar"


def report_charts():
    main = default_chart()
    first = [item for item in CHARTS if item[0] == main]
    return first + [
        item for item in CHARTS
        if item[0] in CHOSEN_CHARTS and item[0] != main
    ]


def tab_plots(parent, payload):

    data = payload["data"]
    main = default_chart()

    picker = tk.Frame(parent, bg=WHITE, highlightbackground=LINE,
                      highlightthickness=1, padx=px(12), pady=px(10))
    picker.pack(fill="x", padx=21, pady=(6, 0))

    header = tk.Frame(picker, bg=WHITE)
    header.pack(fill="x")

    counter = tk.Label(header, font=(FONT, 12), bg=WHITE, fg=MUTED)
    counter.pack(side="left")

    options = tk.Frame(picker, bg=WHITE)
    for i in range(5):
        options.columnconfigure(i, weight=1, uniform="opt")
    round_corners(picker)

    hold = new_holder(
        parent,
        padx=15
    )

    for i in range(2):
        hold.columnconfigure(
            i,
            weight=1,
            uniform="ch"
        )

    cards = {}

    def build_card(kind, title):
        card = tk.Frame(
            hold,
            bg=WHITE,
            highlightbackground=LINE,
            highlightthickness=1
        )

        persian, english = title.split(" (", 1)
        heading_row = tk.Frame(card, bg=WHITE)
        heading_row.pack(anchor="e", padx=10, pady=(8, 0))
        for part in (persian, "(" + english):
            tk.Label(heading_row, text=part, font=(FONT, 14), bg=WHITE, fg=TXT
                     ).pack(side="right", padx=3)

        fig = Figure(
            figsize=(5, 3.2),
            dpi=85,
            facecolor=WHITE
        )

        ax = fig.add_subplot(111)

        draw_charts(
            ax,
            kind,
            data
        )

        fig.tight_layout()

        canvas = FigureCanvasTkAgg(
            fig,
            master=card
        )

        canvas.get_tk_widget()._mpl_figure = fig

        add_hover(fig, canvas, kind, data)
        canvas.draw()

        canvas.get_tk_widget().pack(
            fill="both",
            expand=True,
            padx=px(8),
            pady=px(8)
        )

        round_corners(card)

        return card

    def arrange():
        for i, (kind, title) in enumerate(report_charts()):
            if kind not in cards:
                cards[kind] = build_card(kind, title)
            cards[kind].grid(
                row=i // 2, column=1 - (i % 2), sticky="nsew", padx=6, pady=6
            )

    optional = [item for item in CHARTS if item[0] != main]
    opened = {"value": False}
    menu_button = {}

    def update_counter():
        count = sum(kind in CHOSEN_CHARTS for kind, _ in optional)
        counter.configure(text=f"تعداد انتخاب‌شده: {count}")

    def draw_menu_button():
        if "widget" in menu_button:
            menu_button["widget"].destroy()
        arrow = "▲" if opened["value"] else "▼"
        menu_button["widget"] = make_button(
            header, f"انتخاب نمودارها  {arrow}", VIOLET, toggle_menu,
            width=220, height=42
        )
        menu_button["widget"].pack(side="right")

    def toggle_menu():
        opened["value"] = not opened["value"]
        if opened["value"]:
            options.pack(fill="x", pady=(px(10), 0))
        else:
            options.pack_forget()
        header.after_idle(draw_menu_button)

    def add_option(index, kind, title):
        persian, english = title.split(" (", 1)
        row = tk.Frame(options, highlightthickness=1, cursor="hand2",
                       padx=px(8), pady=px(5))
        row.grid(row=index // 5, column=4 - (index % 5), sticky="nsew",
                 padx=px(3), pady=px(3))
        mark = tk.Label(row, width=2, font=(FONT, 13, "bold"))
        mark.pack(side="right")
        names = tk.Frame(row)
        names.pack(side="right", fill="x", expand=True)
        first = tk.Label(names, text=persian, font=(FONT, 11, "bold"),
                         wraplength=px(135), justify="right")
        first.pack(anchor="e")
        second = tk.Label(names, text=english.rstrip(")"), font=(FONT, 9),
                          wraplength=px(135), justify="right")
        second.pack(anchor="e")
        guidance = tk.Label(names, text=f"مناسب: {CHART_SUITS[kind]}", font=(FONT, 8),
                            wraplength=px(135), justify="right")
        guidance.pack(anchor="e")
        widgets = (row, mark, names, first, second, guidance)

        def paint(hover=False):
            active = kind in CHOSEN_CHARTS
            bg = VIOLET if active else (PALE if hover else WHITE)
            for w in widgets:
                w.configure(bg=bg)
            row.configure(highlightbackground=VIOLET if active or hover else LINE)
            mark.configure(text="✓" if active else "○",
                           fg=WHITE if active else MUTED)
            first.configure(fg=WHITE if active else TXT)
            second.configure(fg=WHITE if active else MUTED)
            guidance.configure(fg="#C9CCF5" if active else "#9AA1BC")

        def toggle(event=None):
            if kind in CHOSEN_CHARTS:
                CHOSEN_CHARTS.remove(kind)
                card = cards.pop(kind, None)
                if card is not None:
                    close_figures(card)
                    card.destroy()
            else:
                CHOSEN_CHARTS.add(kind)
            arrange()
            paint(True)
            update_counter()

        for w in widgets:
            w.bind("<Button-1>", toggle)
        row.bind("<Enter>", lambda e: paint(True))
        row.bind("<Leave>", lambda e: paint())
        paint()

    for index, (kind, title) in enumerate(optional):
        add_option(index, kind, title)

    draw_menu_button()
    update_counter()
    arrange()



def message_axes(ax, text):
    ax.axis("off")
    ax.text(0.5, 0.5, chart_text(text), ha="center", va="center", transform=ax.transAxes)


def numeric_frame():
    return TABLE[0] if TABLE is not None else None


def ordered_values(data):
    frame = numeric_frame()
    if GROUPS is not None and frame is not None and frame.shape[1]:
        return frame.iloc[:, 0].dropna().to_numpy(dtype=float)
    return np.asarray(data, dtype=float)


def xy_data(data):
    frame = numeric_frame()
    if frame is not None and frame.shape[1] >= 2:
        points = frame.iloc[:, :2].dropna()
        return (points.iloc[:, 0].to_numpy(float), points.iloc[:, 1].to_numpy(float),
                str(points.columns[0]), str(points.columns[1]))
    y = ordered_values(data)
    return np.arange(1, len(y) + 1, dtype=float), y, "Observation", "Value"


def value_groups(data):
    frame = numeric_frame()
    if frame is not None and frame.shape[1]:
        if TABLE[1] is not None:
            values = frame.iloc[:, 0]
            keys = TABLE[1].astype("string").str.strip()
            valid = values.notna() & keys.notna() & (keys != "").fillna(False)
            groups = [(str(k), v.to_numpy(float))
                      for k, v in values[valid].groupby(keys[valid])]
            names = [name for name, _ in groups]
            groups = [groups[i] for i in group_order(names, [g[1].sum() for g in groups])]
            if groups:
                return groups
        elif frame.shape[1] >= 2:
            return [(str(c), frame[c].dropna().to_numpy(float))
                    for c in frame.columns if frame[c].notna().any()]
    return [("All", np.asarray(data, dtype=float))]


def panels(ax, count, cols):
    ax.axis("off")
    rows = int(np.ceil(count / cols))
    result = []
    for i in range(count):
        r, c = divmod(i, cols)
        small = ax.inset_axes([c / cols + 0.06, 1 - (r + 1) / rows + 0.11,
                               1 / cols - 0.08, 1 / rows - 0.2])
        small.tick_params(labelsize=6, colors=MUTED)
        result.append(small)
    return result


def lowess(x, y, frac=2 / 3, iterations=3):
    order = np.argsort(x, kind="stable")
    x, y = x[order], y[order]
    grid = np.unique(x)
    if len(grid) > 200:
        grid = np.unique(np.quantile(x, np.linspace(0, 1, 200)))
    k = min(len(x), max(3, int(np.ceil(frac * len(x)))))
    robust = np.ones(len(x))

    for _ in range(iterations + 1):
        fitted = np.empty(len(grid))
        for i, point in enumerate(grid):
            distance = np.abs(x - point)
            limit = np.partition(distance, k - 1)[k - 1] or distance.max() or 1
            w = (1 - np.clip(distance / (limit * 1.0001), 0, 1) ** 3) ** 3 * robust
            if w.sum() <= 0:
                w = (distance <= limit).astype(float)
            mx, my = np.average(x, weights=w), np.average(y, weights=w)
            sxx = np.sum(w * (x - mx) ** 2)
            slope = np.sum(w * (x - mx) * (y - my)) / sxx if sxx > 1e-12 else 0
            fitted[i] = my + slope * (point - mx)
        residual = y - np.interp(x, grid, fitted)
        scale = np.median(np.abs(residual))
        if scale <= 1e-12:
            break
        robust = (1 - np.clip(residual / (6 * scale), -1, 1) ** 2) ** 2

    return grid, fitted


def linear_fit(x, y):
    if len(x) < 2 or np.ptp(x) == 0:
        return None
    slope, intercept = np.polyfit(x, y, 1)
    total = np.sum((y - y.mean()) ** 2)
    error = np.sum((y - (slope * x + intercept)) ** 2)
    return slope, intercept, (1 - error / total if total > 0 else None)


def window_size(n):
    return max(2, min(n, 3 if n < 30 else n // 10))


def nearest(ax, event, x, y, reach=12):
    if len(x) == 0:
        return None
    points = ax.transData.transform(np.column_stack([x, y]).astype(float))
    distance = np.hypot(*(points - (event.x, event.y)).T)
    i = int(np.nanargmin(distance))
    return i if distance[i] <= reach else None


def draw_new(ax, kind, data):
    data = np.asarray(data, dtype=float)

    if kind == "regression":
        x, y, x_name, y_name = xy_data(data)
        fit = linear_fit(x, y)
        if fit is None:
            message_axes(ax, "برای رگرسیون، مقدارهای X باید متفاوت باشند")
            return
        slope, intercept, r2 = fit
        ends = np.array([x.min(), x.max()])
        ax.scatter(x, y, s=18, color=BLUE, alpha=0.6)
        ax.plot(ends, slope * ends + intercept, color=RED,
                label="OLS" if r2 is None else f"OLS (R²={r2:.3f})")
        smooth_x, smooth_y = lowess(x, y)
        ax.plot(smooth_x, smooth_y, color=GREEN, label="LOWESS")

        def tip(event, x=x, y=y):
            i = nearest(ax, event, x, y)
            if i is not None:
                fitted = slope * x[i] + intercept
                return (f"{chart_text(x_name)}: {x[i]:.4g}\n{chart_text(y_name)}: {y[i]:.4g}\n"
                        f"OLS: {fitted:.4g}\nResidual: {y[i] - fitted:.4g}")
            at = event.xdata
            if not x.min() <= at <= x.max():
                return None
            fitted = slope * at + intercept
            if nearest(ax, event, [at], [fitted]) is not None:
                score = "" if r2 is None else f"\nR²: {r2:.3f}"
                return f"OLS: y = {slope:.4g}x + {intercept:.4g}{score}\nx: {at:.4g}\ny: {fitted:.4g}"
            local = np.interp(at, smooth_x, smooth_y)
            if nearest(ax, event, [at], [local]) is not None:
                return f"LOWESS\nx: {at:.4g}\ny: {local:.4g}"
            return None

        ax.tip = tip
        ax.set_xlabel(chart_text(x_name))
        ax.set_ylabel(chart_text(y_name))
        ax.legend(fontsize=8)

    elif kind == "moving":
        series = pd.Series(ordered_values(data))
        w = window_size(len(series))
        x = np.arange(1, len(series) + 1)
        lines = (("Data", series, MUTED),
                 (f"Rolling ({w})", series.rolling(w).mean(), BLUE),
                 ("Expanding", series.expanding().mean(), GREEN),
                 (f"EWM ({w})", series.ewm(span=w).mean(), RED))
        for label, values, color in lines:
            ax.plot(x, values, color=color, label=label,
                    alpha=0.35 if label == "Data" else 1)

        def tip(event):
            i = int(round(event.xdata)) - 1
            if not 0 <= i < len(series):
                return None
            rows = [f"{label}: {'—' if np.isnan(values[i]) else format(values[i], '.4g')}"
                    for label, values, _ in lines]
            return "\n".join([f"Observation: {i + 1}", *rows])

        ax.tip = tip
        ax.set_xlabel("Observation")
        ax.legend(fontsize=7)

    elif kind == "ecdf":
        values = np.sort(data)
        share = np.arange(1, len(values) + 1) / len(values)
        ax.step(np.r_[values[0], values], np.r_[0, share], where="post",
                color=BLUE, label="ECDF")
        ax.set_xlabel("Value")
        ax.set_ylabel("Cumulative probability")

        def tip(event):
            count = int(np.searchsorted(values, event.xdata, side="right"))
            level = count / len(values)
            i = nearest(ax, event, values, share)
            if i is not None:
                count = int(np.searchsorted(values, values[i], side="right"))
                return f"Value: {values[i]:.4g}\n≤ Value: {count} ({count / len(values):.1%})"
            if values[0] <= event.xdata <= values[-1] and nearest(ax, event, [event.xdata], [level]) is not None:
                return f"x: {event.xdata:.4g}\n≤ x: {count} ({level:.1%})"
            return None

        ax.tip = tip

    elif kind == "histmodes":
        percent, density, cumulative = panels(ax, 3, 3)
        weights = np.full(len(data), 100 / len(data))
        edges = hist_edges(data)
        for small, title, color, options in (
                (percent, "Percent", BLUE, {"weights": weights}),
                (density, "Density", VIOLET, {"density": True}),
                (cumulative, "Cumulative %", GREEN, {"weights": weights, "cumulative": True})):
            heights = small.hist(data, bins=edges, color=color, **options)[0]
            small.set_title(title, fontsize=8)

            def tip(event, title=title, heights=heights):
                i = int(np.searchsorted(edges, event.xdata, side="right")) - 1
                if not 0 <= i < len(heights):
                    return None
                label = (class_labels(data, edges, chart=True)[i] if len(data) > GROUP_LIMIT
                         else f"{edges[i]:.4g} – {edges[i + 1]:.4g}")
                return f"{label}\n{title}: {heights[i]:.4g}"

            small.tip = tip
        return

    elif kind == "agg":
        groups = value_groups(data)
        if len(groups) < 2:
            message_axes(ax, "ستون دسته یا دست‌کم دو ستون عددی لازم است")
            return
        groups = groups[:6]
        names = [chart_text(name) for name, _ in groups]
        functions = (("Count", len), ("Sum", np.sum), ("Mean", lambda v: mk(v)[2]),
                     ("Min", np.min), ("Max", np.max))
        for small, (title, function) in zip(panels(ax, 5, 3), functions):
            small.bar(range(len(groups)), [function(v) for _, v in groups], color=BLUE)
            small.set_xticks(range(len(groups)))
            small.set_xticklabels(names, rotation=45, ha="right", fontsize=6)
            small.set_title(title, fontsize=8)

            def tip(event, title=title, function=function):
                i = int(round(event.xdata))
                if not (0 <= i < len(groups) and abs(event.xdata - i) <= 0.4):
                    return None
                return f"{names[i]}\n{title}: {function(groups[i][1]):.4g}"

            small.tip = tip
        return

    elif kind == "density2d":
        x, y, x_name, y_name = xy_data(data)
        heat, contour = panels(ax, 2, 2)
        counts, x_edges, y_edges, _ = heat.hist2d(
            x, y, bins=min(30, max(5, int(np.sqrt(len(x))))), cmap="Blues")

        def heat_tip(event):
            i = int(np.searchsorted(x_edges, event.xdata, side="right")) - 1
            j = int(np.searchsorted(y_edges, event.ydata, side="right")) - 1
            if not (0 <= i < counts.shape[0] and 0 <= j < counts.shape[1]):
                return None
            return (f"{chart_text(x_name)}: {x_edges[i]:.4g} – {x_edges[i + 1]:.4g}\n"
                    f"{chart_text(y_name)}: {y_edges[j]:.4g} – {y_edges[j + 1]:.4g}\n"
                    f"Count: {int(counts[i, j])}")

        heat.tip = heat_tip
        contour.tip = lambda event: (f"{chart_text(x_name)}: {event.xdata:.4g}\n"
                                     f"{chart_text(y_name)}: {event.ydata:.4g}")
        heat.set_title("Heatmap", fontsize=8)
        contour.set_title("Contour (KDE)", fontsize=8)
        try:
            import seaborn as sns
            sns.kdeplot(x=x, y=y, ax=contour, color=BLUE)
        except Exception:
            message_axes(contour, "رسم ممکن نیست")
        for small in (heat, contour):
            small.set_xlabel(chart_text(x_name), fontsize=7)
            small.set_ylabel(chart_text(y_name), fontsize=7)
        return

    elif kind == "corr":
        frame = numeric_frame()
        if frame is None or frame.shape[1] < 2:
            message_axes(ax, "دست‌کم دو ستون عددی از فایل لازم است")
            return
        matrix = frame.iloc[:, :8].corr()
        ax.imshow(matrix, cmap="RdBu_r", vmin=-1, vmax=1)
        names = [chart_text(c) for c in matrix.columns]
        ax.set_xticks(range(len(names)))
        ax.set_yticks(range(len(names)))
        ax.set_xticklabels(names, rotation=30, ha="right")
        ax.set_yticklabels(names)
        for (r, c), value in np.ndenumerate(matrix.to_numpy()):
            ax.text(c, r, "—" if np.isnan(value) else f"{value:.2f}",
                    ha="center", va="center", fontsize=8,
                    color=WHITE if abs(value) > 0.6 else TXT)
        ax.tick_params(labelsize=8, colors=MUTED)

        def tip(event):
            c, r = int(round(event.xdata)), int(round(event.ydata))
            if not (0 <= c < len(names) and 0 <= r < len(names)):
                return None
            value = matrix.iloc[r, c]
            shown = "—" if np.isnan(value) else f"{value:.3f}"
            return f"{names[r]} × {names[c]}\nr: {shown}"

        ax.tip = tip
        return

    ax.grid(alpha=0.16, linestyle="--")
    ax.tick_params(labelsize=8, colors=MUTED)


def new_info(kind, data):
    data = np.asarray(data, dtype=float)

    if kind == "regression":
        x, y, x_name, y_name = xy_data(data)
        rows = [(None, f"X: {x_name}، Y: {y_name}؛ تعداد: {len(x)}")]
        fit = linear_fit(x, y)
        if fit is None:
            return rows + [(None, "رگرسیون قابل محاسبه نیست.")]
        slope, intercept, r2 = fit
        rows += [(RED, f"شیب: {slope:.4g}، عرض از مبدأ: {intercept:.4g}")]
        if r2 is not None:
            r = np.corrcoef(x, y)[0, 1]
            rows += [(None, f"همبستگی r: {r:.3f}، ضریب تعیین R2: {r2:.3f}")]
        return rows + [(GREEN, "منحنی LOWESS: روند موضعی داده‌ها")]
    if kind == "moving":
        return [(None, f"اندازه پنجره: {window_size(len(ordered_values(data)))}"),
                (BLUE, "میانگین متحرک"), (GREEN, "میانگین تجمعی"), (RED, "میانگین نمایی")]
    if kind == "agg":
        return [(None, f"{name}: تعداد {len(v)}، میانگین {mk(v)[2]:.4g}، میانه {mk(v)[3]:.4g}")
                for name, v in value_groups(data)[:6]]
    texts = {
        "ecdf": "ارتفاع منحنی: نسبت داده‌های کوچک‌تر یا مساوی هر مقدار",
        "histmodes": "هیستوگرام به صورت درصد، چگالی و درصد تجمعی",
        "density2d": "تراکم مشترک دو متغیر",
        "corr": "ضریب همبستگی پیرسون بین ۱- و ۱؛ همبستگی به معنی علیت نیست.",
    }
    return [(None, texts[kind])]


NEW_CHARTS = [
    ("regression", "خط رگرسیون و هموارسازی (Regression & LOWESS)"),
    ("corr", "ماتریس همبستگی (Correlation Heatmap)"),
    ("moving", "میانگین متحرک (Moving Averages)"),
    ("ecdf", "توزیع تجمعی تجربی (ECDF)"),
    ("histmodes", "حالت‌های هیستوگرام (Histogram Modes)"),
    ("agg", "تجمیع دسته‌ها (Aggregations)"),
    ("density2d", "چگالی دوبعدی (2D Density)"),
]
NEW_KINDS = tuple(kind for kind, _ in NEW_CHARTS)
CHARTS += NEW_CHARTS


TABS = [
    ("شاخص‌های توصیفی", tab_basic),
    ("پراکندگی و موقعیت", tab_spread_position),
    ("شکل توزیع", tab_shape),
    ("مصورسازی", tab_plots)
]


def rtl(value):
    value = re.sub(r"(?<!\w)-(?=\d)", "\u200e-", str(value))
    if arabic_reshaper is not None and get_display is not None:
        base = "R" if re.search("[\u0600-\u06FF]", value) else None
        return get_display(arabic_reshaper.reshape(value), base_dir=base)
    return value


def chart_info(kind, data, ax):
    if not fits_data(kind):
        return [(None, "این نمودار برای این داده کیفی تعریف نمی‌شود.")]

    if kind in NEW_KINDS:
        return new_info(kind, data)

    data = np.asarray(data, dtype=float)
    raw = stat_data(data)
    if kind in RAW_KINDS:
        data = raw
    frame = TABLE[0] if TABLE is not None else None
    multi = frame is not None and frame.shape[1] >= 2
    what = "جمع مقدار هر دسته" if GROUPS is not None and kind not in RAW_KINDS else "مقدار داده‌ها"
    q1, median, q3 = mp(data)[:3]
    mean = mk(raw)[2]
    total = len(data)
    common = [(None, f"{what}؛ تعداد: {total}"),
              (None, f"از {fmt(mk(data)[0])} تا {fmt(mk(data)[1])}")]
    if DATA_KIND == "کیفی":
        what = "تعداد هر دسته"
        common = [(None, f"تعداد داده‌ها: {total}؛ تعداد دسته‌ها: {len(GROUPS[1])}")]
    to_hex = matplotlib.colors.to_hex

    def legend():
        names = []
        if frame is not None:
            names += list(frame.columns)
        if TABLE is not None and TABLE[1] is not None:
            names += list(TABLE[1].dropna().unique())
        original = {chart_text(n): str(n) for n in names + ["سایر"]}
        rows = []
        for handle, label in zip(*ax.get_legend_handles_labels()):
            color = (handle.get_facecolor()[0] if hasattr(handle, "get_offsets")
                     else handle.get_color())
            rows.append((to_hex(color), original.get(label, label)))
        return rows

    if kind in ("bar", "pie"):
        if GROUPS is not None:
            dated = kind == "bar" and is_date_names(GROUPS[1])
            order = (group_order(GROUPS[1], GROUPS[2]) if dated
                     else np.argsort(-GROUPS[2], kind="stable"))
            names = [str(GROUPS[1][i]) for i in order]
            counts = [GROUPS[2][i] for i in order]
            limit = len(names) if dated else (15 if kind == "bar" else 10)
            if len(names) > limit:
                names = names[:limit] + ["سایر"]
                counts = counts[:limit] + [GROUPS[2][order[limit:]].sum()]
        else:
            values, counts = np.unique(data, return_counts=True)
            names = [fmt(v) for v in values]
            if is_category_data(data):
                names, counts = CLASSES["names"], CLASSES["counts"]
            elif is_grouped(data) or len(values) > (18 if kind == "bar" else 10):
                bounds, counts = make_classes(data)
                names = class_labels(data, bounds)
        if kind == "bar":
            top = int(np.argmax(counts)) if len(counts) else 0
            rows = [(None, "ارتفاع هر میله " + ("مقدار دسته" if GROUPS is not None and DATA_KIND != "کیفی" else "فراوانی") + " را نشان می‌دهد.")]
            if not is_category_data(data) and (is_grouped(data) or (GROUPS is None and len(np.unique(data)) > 18)):
                return common + rows + [(None, "داده‌ها به بازه‌های پیوسته گروه‌بندی شده‌اند.")]
            return common + rows + [(None, f"بلندترین: {names[top]} ({fmt(counts[top])})")]
        wedges = [w for w in ax.patches if hasattr(w, "theta1")]
        if not wedges:
            return common + [(None, "برای مقادیر منفی، نمودار دایره‌ای رسم نمی‌شود.")]
        used = [(n, c) for n, c in zip(names, counts) if c > 0]
        rows = [(to_hex(w.get_facecolor()), f"{n}: تعداد {fmt(c)}، سهم {(w.theta2 - w.theta1) / 3.6:.1f} درصد")
                for w, (n, c) in zip(wedges, used)]
        return [(None, "هر رنگ مربوط به:")] + rows

    spread = [(None, f"چارک اول: {fmt(q1)}، چارک سوم: {fmt(q3)}")]
    centers = [(RED, f"میانگین: {fmt(mean)}"), (GREEN, f"میانه: {fmt(mk(raw)[3])}")]
    if kind == "hist":
        return common + [("#A9C1F5", "ستون‌ها: فراوانی هر بازه")] + centers + (
            [(to_hex(ax.lines[0].get_color()), "منحنی نرمال برای مقایسه")]
            if ax.lines and ax.lines[0].get_label() == "Normal" else [])
    if kind == "kde":
        return common + [("#A9C1F5", "سطح زیر منحنی: تراکم داده‌ها")] + centers
    if kind == "box":
        iqr = q3 - q1
        outliers = int(((data < q1 - 1.5 * iqr) | (data > q3 + 1.5 * iqr)).sum())
        return common + [("#C7D6F8", f"جعبه: از {fmt(q1)} تا {fmt(q3)}"),
                         (RED, f"خط میانه: {fmt(median)}"),
                         (None, f"لوزی سفید، میانگین: {fmt(mean)}"),
                         (ORANGE, f"داده‌های پرت: {outliers}")]
    if kind == "stem":
        return common + [(None, "رقم آخر هر عدد برگ و رقم‌های قبل از آن ساقه است."),
                         (None, "کلید خواندن (Key) زیر نمودار آمده است.")]
    if kind == "poly":
        return common + [(BLUE, "هر نقطه: فراوانی در مرکز یک بازه")]
    if kind == "spider":
        if GROUPS is not None and len(GROUPS[1]) >= 3:
            return common + [(BLUE, "هر محور یک دسته است (حداکثر هشت دسته بزرگ‌تر).")]
        return common + [(BLUE, "محورهای D1 تا D9 دهک‌های داده‌ها هستند.")] + spread
    if kind == "matrix":
        if not multi:
            return [(None, "این نمودار به دست‌کم دو ستون عددی از فایل نیاز دارد.")]
        return [(None, "قطر: توزیع هر ستون؛ بقیه خانه‌ها: رابطه هر دو ستون."),
                (None, "ستون‌ها: " + "، ".join(str(c) for c in frame.columns[:4]))]
    if kind == "scatter":
        note = [(None, "هر نقطه یک مشاهده است.")]
        if legend() and legend()[0][1].startswith("Q"):
            note.append((None, "Q1 تا Q4: ربعی که مقدار در آن قرار دارد."))
        return common + note + sorted(legend(), key=lambda row: row[1])
    if kind in ("line", "area"):
        rows = legend()
        text = "تغییر مقدارها به ترتیب مشاهده‌ها" if GROUPS is None else ("مقدار دسته‌ها به ترتیب تاریخ" if is_date_names(GROUPS[1])
                                                     else "مقدار دسته‌ها از بزرگ به کوچک")
        return common + [(None, text)] + (rows or [(BLUE, what)])
    if kind == "dot":
        text = "هر نقطه یک دسته" if GROUPS is not None else "نقطه‌های روی هم: تکرار یک مقدار"
        return common + [(BLUE, text)] + ([] if DATA_KIND == "کیفی" else centers[:1])
    size = "اندازه حباب: قدر مطلق ستون آخر (تا ستون سوم)" if multi else "اندازه و ارتفاع حباب: فراوانی مقدار"
    return common + [(BLUE, size)]


def write_report(data, parent, output_path):
    if data is None:
        messagebox.showwarning(
            "گزارش PDF",
            "ابتدا داده‌ها را تحلیل کنید.",
            parent=parent
        )
        return

    data = np.asarray(data, dtype=float)

    if len(data) < 2 or not np.all(np.isfinite(data)):
        messagebox.showerror(
            "خطا",
            "داده‌های معتبر برای تهیه گزارش وجود ندارد.",
            parent=parent
        )
        return

    if arabic_reshaper is None or get_display is None:
        messagebox.showerror(
            "کتابخانه‌های موردنیاز",
            "برای نمایش صحیح فارسی در PDF، این دستور را در ترمینال اجرا کنید:\n\npip install arabic-reshaper python-bidi",
            parent=parent
        )
        return

    font_candidates = [
        os.path.join(FONT_DIR, "Vazirmatn-Regular.ttf"),
        r"C:\Windows\Fonts\tahoma.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\Arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf"
    ]

    font_path = next(
        (path for path in font_candidates if os.path.isfile(path)),
        None
    )

    if font_path is None:
        font_path = filedialog.askopenfilename(
            parent=parent,
            title="انتخاب فونت فارسی",
            filetypes=[("TrueType Font", "*.ttf")]
        )

    if not font_path:
        return

    try:
        pdfmetrics.registerFont(TTFont("StatisticsFont", font_path))

        navy = colors.HexColor("#101A4F")
        blue = colors.HexColor("#1D5FD1")
        pale = colors.HexColor("#E9ECFA")
        line = colors.HexColor("#DDE3F2")
        muted = colors.HexColor("#5B6485")
        white = colors.white

        title_style = ParagraphStyle(
            "StatisticsTitle",
            fontName="StatisticsFont",
            fontSize=23,
            leading=34,
            alignment=TA_CENTER,
            textColor=navy,
            spaceAfter=12
        )

        subtitle_style = ParagraphStyle(
            "StatisticsSubtitle",
            fontName="StatisticsFont",
            fontSize=13,
            leading=22,
            alignment=TA_CENTER,
            textColor=muted
        )

        section_style = ParagraphStyle(
            "StatisticsSection",
            fontName="StatisticsFont",
            fontSize=15,
            leading=24,
            alignment=TA_RIGHT,
            textColor=blue,
            spaceBefore=10,
            spaceAfter=8
        )

        normal_style = ParagraphStyle(
            "StatisticsNormal",
            fontName="StatisticsFont",
            fontSize=10,
            leading=18,
            alignment=TA_RIGHT,
            textColor=navy
        )

        small_style = ParagraphStyle(
            "StatisticsSmall",
            fontName="StatisticsFont",
            fontSize=8,
            leading=13,
            alignment=TA_CENTER,
            textColor=navy
        )

        header_style = ParagraphStyle(
            "StatisticsHeader",
            fontName="StatisticsFont",
            fontSize=8,
            leading=13,
            alignment=TA_CENTER,
            textColor=white
        )

        def para(value, style=normal_style):
            shaped = rtl(value)
            return Paragraph(escape(shaped), style)

        def wrapped(text, width, style):
            lines = [""]
            for word in str(text).split():
                trial = f"{lines[-1]} {word}".strip()
                if lines[-1] and pdfmetrics.stringWidth(rtl(trial), style.fontName, style.fontSize) > width:
                    lines.append(word)
                else:
                    lines[-1] = trial
            return Paragraph("<br/>".join(escape(rtl(x)) for x in lines), style)

        def info_box(rows):
            style = ParagraphStyle("Info", parent=small_style, alignment=TA_RIGHT)
            cells = [[wrapped(text, 4.6 * cm, style), ""] for _, text in rows]
            box = Table(cells, colWidths=[5.1 * cm, 0.4 * cm], rowHeights=None)
            commands = [("BOX", (0, 0), (-1, -1), 0.8, line),
                        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FAFBFF")),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("RIGHTPADDING", (1, 0), (1, -1), 5),
                        ("LEFTPADDING", (1, 0), (1, -1), 0)]
            for i, (color, _) in enumerate(rows):
                if color:
                    swatch = Table([[""]], colWidths=[7], rowHeights=[7])
                    swatch.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), colors.HexColor(color))]))
                    cells[i][1] = swatch
                else:
                    commands.append(("SPAN", (0, i), (1, i)))
            box = Table(cells, colWidths=[5.0 * cm, 0.6 * cm])
            box.setStyle(TableStyle(commands))
            return box

        def section(title):
            return [
                Spacer(1, 7),
                para(title, section_style)
            ]

        def make_table(headers, rows, widths=None):
            table_data = [
                [para(item, header_style) for item in reversed(headers)]
            ]

            for row in rows:
                table_data.append([
                    para(item, small_style)
                    for item in reversed(row)
                ])

            table = Table(
                table_data,
                colWidths=widths,
                repeatRows=1,
                hAlign="RIGHT"
            )

            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), blue),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("BACKGROUND", (0, 1), (-1, -1), white),
                ("GRID", (0, 0), (-1, -1), 0.45, line),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, pale])
            ]))
            return table

        def footer(canvas, doc):
            canvas.saveState()
            canvas.setStrokeColor(line)
            canvas.setLineWidth(0.6)
            canvas.line(1.7 * cm, 1.35 * cm, A4[0] - 1.7 * cm, 1.35 * cm)
            canvas.setFont("StatisticsFont", 8)
            canvas.setFillColor(muted)
            page_text = rtl(f"گزارش Statistics | صفحه {doc.page}")
            canvas.drawRightString(A4[0] - 1.7 * cm, 0.9 * cm, page_text)
            canvas.restoreState()

        raw = stat_data(data)
        min1, max1, mean1, median1, mode1, trimmed_mean = mk(raw)
        (
            var_population,
            var_sample,
            std_population,
            std_sample,
            data_range,
            q1,
            q3,
            iqr,
            cv_population,
            cv_sample
        ) = vp(raw)

        q1, q2, q3, deciles = mp(raw)
        shape = describe_shape(raw)

        story = []

        story.extend([
            Spacer(1, 3.0 * cm),
            para("Statistics", title_style),
            para("گزارش جامع آمار توصیفی", title_style),
            para("Descriptive Statistics Toolkit", subtitle_style),
            Spacer(1, 1.2 * cm),
            para(f"تاریخ تهیه گزارش: {datetime.now().strftime('%Y/%m/%d - %H:%M')}", subtitle_style),
            Spacer(1, 0.5 * cm),
            para(f"تعداد مشاهدات: {len(raw)}", subtitle_style),
            Spacer(1, 0.3 * cm),
            para(f"تعداد مقادیر متمایز: {len(np.unique(raw))}", subtitle_style),
            Spacer(1, 0.3 * cm),
            *([para(SOURCE, subtitle_style)] if SOURCE else []),
            wrapped(DATA_TYPE, 15 * cm, subtitle_style),
            PageBreak()
        ])

        if DATA_KIND == "کیفی":
            names, counts = GROUPS[1], GROUPS[2]
            top = counts.max()
            modes = "، ".join(str(n) for n, c in zip(names, counts) if c == top)
            if len(names) > 1 and np.all(counts == top):
                modes = "مد نداریم"

            story.extend(section("۱. خلاصه داده‌های کیفی"))
            story.append(make_table(
                ["شاخص", "مقدار"],
                [("تعداد مشاهدات", str(len(data))),
                 ("تعداد دسته‌ها", str(len(names))),
                 ("مد", modes)],
                [8 * cm, 8 * cm]
            ))
            story.extend(section("۲. جدول توزیع فراوانی"))
            story.append(make_table(
                [GROUPS[0], "فراوانی مطلق", "فراوانی نسبی",
                 "فراوانی تجمعی", "فراوانی نسبی تجمعی"],
                table_rows(data),
                [3.0 * cm, 2.6 * cm, 2.6 * cm, 3.0 * cm, 5.2 * cm]
            ))

        else:
            story.extend(section("۱. معرفی مجموعه داده و شاخص‌های مرکزی"))
            story.append(para(
                f"این گزارش بر اساس {len(raw)} مشاهده عددی تهیه شده است. "
                + (f"شاخص‌ها بر اساس دسته‌بندی استرجز و از {fmt(min1)} تا {fmt(max1)} محاسبه شده‌اند."
                 if use_classes(raw) and CLASSES is None else
                 f"کمترین مقدار داده‌ها {fmt(min1)} و بیشترین مقدار آن‌ها {fmt(max1)} است.")
            ))
            if SOURCE:
                story.append(para(SOURCE))
            story.append(wrapped(DATA_TYPE, 15 * cm, normal_style))
            story.append(Spacer(1, 8))
            story.append(make_table(
                ["شاخص", "مقدار"],
                [
                    ("تعداد مشاهدات", str(len(raw))),
                    ("حد پایین گروه اول" if use_classes(raw) and CLASSES is None else "کمترین مقدار", fmt(min1)),
                    ("حد بالای گروه آخر" if use_classes(raw) and CLASSES is None else "بیشترین مقدار", fmt(max1)),
                    ("میانگین", fmt(mean1)),
                    ("میانه", fmt(median1)),
                    ("مد", mode_text(mode1)),
                    ("میانگین تعدیل‌شده ۵٪", fmt(trimmed_mean))
                ],
                [8 * cm, 8 * cm]
            ))

            story.extend(section("۲. جدول توزیع فراوانی"))
            frequency = table_rows(data)
            class_widths = [3.4 * cm, 2.6 * cm, 2.4 * cm, 2.4 * cm, 2.2 * cm, 4.0 * cm]
            story.append(make_table(
                list(table_headers(data)),
                frequency,
                {5: [3.0 * cm, 2.6 * cm, 2.6 * cm, 3.0 * cm, 5.2 * cm], 6: class_widths,
                 8: [w * cm for w in (2.9, 2.1, 2.0, 1.9, 1.8, 1.8, 1.8, 3.2)]}[len(table_headers(data))]
            ))

            if has_extra_classes(data):
                story.append(Spacer(1, 8))
                story.append(make_table(list(CLASS_HEADERS), class_table(data), class_widths))
            
            story.extend(section("۳. شاخص‌های پراکندگی"))
            story.append(make_table(
                ["شاخص", "مقدار"],
                [
                    ("واریانس جامعه", fmt(var_population)),
                    ("واریانس نمونه", fmt(var_sample)),
                    ("انحراف معیار جامعه", fmt(std_population)),
                    ("انحراف معیار نمونه", fmt(std_sample)),
                    ("دامنه تغییرات", fmt(data_range)),
                    ("دامنه میان‌چارکی (IQR)", fmt(iqr)),
                    ("ضریب تغییرات جامعه", fmt(cv_population) + ("٪" if cv_population is not None else "")),
                    ("ضریب تغییرات نمونه", fmt(cv_sample) + ("٪" if cv_sample is not None else ""))
                ],
                [8 * cm, 8 * cm]
            ))

            story.extend(section("۴. چارک‌ها"))
            story.append(make_table(
                ["چارک", "مقدار"],
                [
                    ("چارک اول (Q1)", fmt(q1)),
                    ("چارک دوم (Q2)", fmt(q2)),
                    ("چارک سوم (Q3)", fmt(q3))
                ],
                [8 * cm, 8 * cm]
            ))

            story.extend(section("۵. دهک‌ها"))
            story.append(make_table(
                ["دهک", "مقدار"],
                [
                    (f"دهک {index + 1}", fmt(value))
                    for index, value in enumerate(deciles)
                ],
                [8 * cm, 8 * cm]
            ))

            story.extend(section("۶. تحلیل شکل توزیع"))
            if shape is None:
                story.append(para(
                    "تمام داده‌ها یا نقطه‌های میانی دسته‌ها برابر هستند؛ بنابراین چولگی و کشیدگی قابل محاسبه نیست."
                ))
            else:
                skew, kurt, excess, skew_text, kurt_text, interpretation, normal = shape
                story.append(make_table(
                    ["شاخص", "مقدار"],
                    [
                        ("چولگی", fmt(skew)),
                        ("کشیدگی", fmt(kurt)),
                        ("کشیدگی اضافی", fmt(excess)),
                        ("وضعیت تقریبی", "مشابه توزیع نرمال" if normal else "متفاوت از توزیع نرمال")
                    ],
                    [8 * cm, 8 * cm]
                ))
                story.append(Spacer(1, 8))
                story.append(para(skew_text))
                story.append(para(kurt_text))
                story.append(para(interpretation))

        story.append(PageBreak())
        story.extend(section("۳. نمودارهای آماری" if DATA_KIND == "کیفی" else "۷. نمودارهای آماری"))

        with tempfile.TemporaryDirectory() as temp_dir:
            for index, (kind, chart_title) in enumerate(report_charts()):
                if index > 0 and index % 2 == 0:
                    story.append(PageBreak())

                fig, ax = plt.subplots(figsize=(6.6, 4.6), dpi=150)
                fig.patch.set_facecolor("white")
                draw_charts(ax, kind, data)
                if kind == "pie" and ax.get_legend() is not None:
                    ax.get_legend().remove()
                info = chart_info(kind, data, ax)
                fig.tight_layout()

                image_path = os.path.join(temp_dir, f"chart_{index}.png")
                fig.savefig(
                    image_path,
                    dpi=160,
                    bbox_inches="tight",
                    facecolor="white"
                )
                plt.close(fig)

                story.append(para(chart_title, section_style))
                chart_image = Image(
                    image_path,
                    width=11.6 * cm,
                    height=9.5 * cm,
                    kind="proportional"
                )
                side = Table([[chart_image, info_box(info)]], colWidths=[11.7 * cm, 5.9 * cm])
                side.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                          ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                          ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
                story.append(side)

            doc = SimpleDocTemplate(
                output_path,
                pagesize=A4,
                rightMargin=1.7 * cm,
                leftMargin=1.7 * cm,
                topMargin=1.7 * cm,
                bottomMargin=1.8 * cm,
                title="Descriptive Statistics Report",
                author="Statistics"
            )

            doc.build(
                story,
                onFirstPage=footer,
                onLaterPages=footer
            )

        return True

    except Exception as error:
        messagebox.showerror(
            "خطا در تهیه گزارش PDF",
            str(error),
            parent=parent
        )


def choose_report_columns(parent):
    dialog = tk.Toplevel(parent, bg=BG)
    dialog.withdraw()
    dialog.title("محتوای گزارش")
    dialog.resizable(False, False)
    dialog.transient(parent)

    body = tk.Frame(dialog, bg=BG, padx=px(22), pady=px(18))
    body.pack(fill="both", expand=True)
    tk.Label(body, text="خروجی از کدام ستون مقدار می‌خواهید؟",
             font=(FONT, 15, "bold"), bg=BG, fg=TXT).pack(anchor="e")
    tk.Label(body, text="برای هر ستون یک فایل PDF جداگانه ساخته می‌شود.",
             font=(FONT, 11), bg=BG, fg=MUTED).pack(anchor="e", pady=(0, px(10)))

    result = []

    def choose(indexes):
        result.extend(indexes)
        dialog.destroy()

    holder = ScrollableFrame(body)
    holder.canvas.configure(width=px(380), height=px(min(len(DATASETS), 6) * 48))
    holder.pack(fill="both")

    for i, item in enumerate(DATASETS):
        make_button(holder.inner, item["name"], WHITE, lambda x=i: choose([x]),
                    width=360, height=40, text_color=TXT, border=LINE).pack(pady=px(4))

    buttons = tk.Frame(body, bg=BG)
    buttons.pack(pady=(px(14), 0))
    make_button(buttons, "همه ستون‌ها", VIOLET,
                lambda: choose(range(len(DATASETS))), width=170, height=44
                ).pack(side="right", padx=px(6))
    make_button(buttons, "انصراف", WHITE, dialog.destroy, width=120, height=44,
                text_color=MUTED, border=LINE).pack(side="right", padx=px(6))

    dialog.bind("<Escape>", lambda e: dialog.destroy())
    dialog.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - dialog.winfo_reqwidth()) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - dialog.winfo_reqheight()) // 2
    dialog.geometry(f"+{max(x, 0)}+{max(y, 0)}")
    dialog.deiconify()
    dialog.wait_visibility()
    dialog.grab_set()
    parent.wait_window(dialog)

    return result


def column_report_path(base, column):
    stem, extension = os.path.splitext(base)
    safe = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", str(column)).strip(" .")[:60] or "column"
    path = f"{stem}_{safe}{extension}"
    number = 2
    while os.path.exists(path):
        path = f"{stem}_{safe}_{number}{extension}"
        number += 1
    return path


def export_pdf(data, parent):
    if data is None:
        messagebox.showwarning("گزارش PDF", "ابتدا داده‌ها را تحلیل کنید.", parent=parent)
        return

    chosen = [ACTIVE]

    if len(DATASETS) > 1:
        chosen = choose_report_columns(parent)
        if not chosen:
            return

    output_path = filedialog.asksaveasfilename(
        parent=parent,
        title="ذخیره گزارش آماری",
        defaultextension=".pdf",
        filetypes=[("PDF", "*.pdf")],
        initialfile="Statistics_Report.pdf"
    )

    if not output_path:
        return

    previous = ACTIVE
    saved = []

    try:
        for index in chosen:
            values = activate(index)
            path = (column_report_path(output_path, DATASETS[index]["name"])
                    if len(chosen) > 1 else output_path)
            if not write_report(values, parent, path):
                break
            saved.append(path)
    finally:
        activate(previous)

    if saved:
        messagebox.showinfo(
            "گزارش آماده شد",
            "گزارش PDF با موفقیت ذخیره شد:\n" + "\n".join(saved),
            parent=parent
        )


def fix_shortcuts(event):
    if event.keysym.lower() in ("a", "c", "v", "x", "z"):
        return None
    action = {65: "<<SelectAll>>", 67: "<<Copy>>", 86: "<<Paste>>",
              88: "<<Cut>>", 90: "<<Undo>>"}.get(event.keycode)
    if action is None:
        return None
    event.widget.event_generate(action)
    return "break"


def enable_touch_scroll(win):
    drag = {}

    def start(event):
        drag.clear()
        widget = event.widget
        if isinstance(widget, str) or widget.winfo_class() in ("Text", "Entry", "TScrollbar"):
            return
        while widget is not None and not isinstance(widget, ScrollableFrame):
            widget = widget.master
        if widget is not None:
            drag.update(frame=widget, y=event.y_root, top=widget.canvas.yview()[0])

    def move(event):
        if not drag:
            return
        frame = drag["frame"]
        height = frame.inner.winfo_height()
        distance = event.y_root - drag["y"]
        if height > frame.canvas.winfo_height() and abs(distance) > px(8):
            frame.canvas.yview_moveto(drag["top"] - distance / height)

    win.bind_all("<ButtonPress-1>", start, add="+")
    win.bind_all("<B1-Motion>", move, add="+")


def run_app():

    load_fonts()
    win = tk.Tk()

    win.title("Statistics")

    win.geometry(f"{px(1200)}x{px(750)}")
    win.minsize(min(px(1000), win.winfo_screenwidth() - 80), min(px(650), win.winfo_screenheight() - 120))

    win.after(
        100,
        lambda: win.state("zoomed")
    )

    win.configure(bg=BG)

    win.tk.call("tk", "scaling", 1.25 * SCALE)
    pick_font()
    for widget_class in ("Text", "Entry"):
        win.bind_class(widget_class, "<Control-KeyPress>", fix_shortcuts)
    enable_touch_scroll(win)

    for font_name in (
        "TkDefaultFont",
        "TkTextFont",
        "TkMenuFont",
        "TkHeadingFont"
    ):

        try:

            default_font = tkfont.nametofont(
                font_name
            )

            default_font.configure(
                family=FONT,
                size=13,
                weight="bold"
            )

        except tk.TclError:
            pass

    st = ttk.Style()

    st.theme_use("clam")

    st.configure(
        "Treeview",
        font=(FONT, 13),
        rowheight=px(34),
        background=WHITE,
        fieldbackground=WHITE,
        foreground=TXT,
        borderwidth=0
    )

    st.configure(
        "Treeview.Heading",
        font=(FONT, 14),
        background=PALE,
        foreground=TXT,
        relief="flat"
    )

    st.configure(
        "Vertical.TScrollbar",
        background=PALE,
        troughcolor=BG,
        bordercolor=BG,
        arrowcolor=TXT
    )

    start_page = tk.Frame(
        win,
        bg=BG
    )

    input_page = tk.Frame(
        win,
        bg=BG
    )

    output_page = tk.Frame(
        win,
        bg=BG
    )

    last = {
        "page": start_page
    }

    data_state = {
        "data": None
    }

    mode = tk.StringVar(
        value="manual"
    )

    file_path = {
        "path": ""
    }

    input_widgets = {}


    def show_page(page):

        for p in (
            start_page,
            input_page,
            output_page
        ):

            p.place_forget()

        page.place(
            relx=0,
            rely=0,
            relwidth=1,
            relheight=1
        )

    def choose_file():

        path = filedialog.askopenfilename(
            parent=win,
            title="انتخاب فایل داده",
            filetypes=[
                (
                    "CSV / Excel",
                    "*.csv *.xlsx *.xls"
                ),
                (
                    "CSV",
                    "*.csv"
                ),
                (
                    "Excel",
                    "*.xlsx *.xls"
                )
            ]
        )

        if not path:
            return

        file_path["path"] = path

        if "file_name_label" in input_widgets:

            input_widgets["file_name_label"].configure(
                text=os.path.basename(path),
                fg=BLUE
            )

    def get_data():

        global GROUPS
        source_text = ""
        file_items = None

        groups = None

        source = None

        selected_mode = selected = mode.get()

        if selected == "manual":
            manual_text = input_widgets["entry"].get("1.0", "end").strip()
            try:
                nums = vk(manual_text)
                GROUPS = None
            except ValueError:
                categories = vk_qualitative(manual_text)
                labels, counts = np.unique(np.asarray(categories, dtype=str), return_counts=True)
                GROUPS = ("دسته", labels.tolist(), counts.astype(float))
                nums = np.repeat(np.arange(len(labels), dtype=float), counts.astype(int))

        elif selected == "random":

            name = input_widgets["distribution"].get()
            label1, _, label2, _ = DISTRIBUTIONS[name]
            try:
                count = int(input_widgets["count"].get())
                first = float(input_widgets["first"].get())
                second = float(input_widgets["second"].get()) if label2 else None
            except ValueError:
                raise ValueError("تعداد باید صحیح و پارامترها عددی باشند.")
            nums = vr(count, name, first, second)
            source_text = f"شبیه‌سازی از توزیع {name} — {label1} {fmt(first)}"
            if label2:
                source_text += f"، {label2} {fmt(second)}"
        else:

            table, numeric = vf(
                file_path["path"]
            )

            names = list(numeric)
            choice = choose_columns(win, table, names)

            if choice is None:
                return None

            categories, selected = choice

            frame = table[selected].apply(pd.to_numeric, errors="coerce")
            category = None

            if categories:
                keys = [
                    table[c].astype("string").str.strip()
                    .str.translate(ARABIC_LETTERS).replace("", pd.NA)
                    for c in categories
                ]
                category = (
                    keys[0].str.cat(keys[1:], sep=" / ") if len(keys) > 1
                    else keys[0]
                )

            if not selected and not categories:
                raise ValueError("در فایل انتخاب‌شده ستون عددی پیدا نشد.")

            file_items = []

            for column in selected or [None]:
                column_groups = None

                if categories and not column:
                    labels, values = group_totals(table, categories, [])
                    column_groups = (" / ".join(categories), labels, values)
                elif not categories:
                    values = numeric[column]

                classes = None

                if categories and column:
                    # هر دسته کاربر یک گروه است؛ تعداد اعضا، کمترین و بیشترین آن
                    numbers = frame[column]
                    valid = numbers.notna() & category.notna()
                    classes = category_classes(
                        numbers[valid].astype(float), category[valid].astype(str),
                        " / ".join(categories)
                    )
                    values = classes["data"]
                    column_groups = None

                ordered = ([column] if column else []) + [c for c in selected if c != column]

                file_items.append({
                    "name": column,
                    "data": values,
                    "groups": column_groups,
                    "table": (frame[ordered], category),
                    "raw": numeric[column] if column and not categories else None,
                    "classes": classes,
                    "source": (
                        f"ستون مقدار: {column}"
                        + (f" — شاخص‌ها بر اساس دسته‌بندی {' / '.join(categories)}" if categories else "")
                    ) if column else ""
                })

        if file_items is None:
            items = [{
                "name": None, "data": nums, "table": None, "source": source_text,
                "groups": GROUPS if selected_mode == "manual" else None
            }]
        else:
            items = file_items

        for item in items:
            values = np.asarray(item["data"], dtype=float)
            prefix = f"ستون «{item['name']}»: " if item["name"] else ""

            if not np.all(np.isfinite(values)):
                raise ValueError(prefix + "داده‌ها دارای مقادیر نامعتبر NaN یا Inf هستند.")

            if len(values) < 2:
                raise ValueError(prefix + "حداقل دو داده عددی معتبر لازم است.")

            if selected_mode == "manual" and item["groups"] is not None:
                kind = "کیفی"
            elif selected_mode == "random":
                kind = "گسسته" if name in DISCRETE_DISTRIBUTIONS else "پیوسته"
            elif item["name"] and item["groups"] is None:
                kind = detect_type(item["table"][0][item["name"]])
            elif item["groups"] is not None and not item["name"]:
                kind = "گسسته"
            else:
                kind = detect_type(values)

            item["data"] = values
            item["kind"] = kind

        DATASETS[:] = items
        CHOSEN_CHARTS.clear()

        return activate(0)

    # دیتاها ذخیره می‌شن و بعد صفحه نتایج باز میشه
    def show_results(data, came_from):

        data_state["data"] = data

        last["page"] = came_from

        fill_tabs()

        show_page(output_page)

    def submit_data():

        try:

            data = get_data()

            if data is None:
                return

            show_results(
                data,
                input_page
            )

        except Exception as error:

            messagebox.showerror(
                "خطا در ورود داده",
                str(error),
                parent=win
            )

    middle = tk.Frame(
        start_page,
        bg=BG
    )

    middle.place(
        relx=0.5,
        rely=0.5,
        anchor="center"
    )

    tk.Label(
        middle,
        text="ابزار جامع آمار توصیفی و مصورسازی داده‌ها",
        font=(FONT, 21, "bold"),
        bg=BG,
        fg=TXT
    ).pack(
        pady=(0, 8)
    )

    tk.Label(
        middle,
        text="داده‌های خود را وارد کنید و تحلیل آماری آن‌ها را مشاهده کنید.",
        font=(FONT, 15),
        bg=BG,
        fg=MUTED
    ).pack()

    cards = tk.Frame(
        middle,
        bg=BG
    )

    cards.pack(pady=30)

    # با انتخاب هر روش صفحه ورود اطلاعات مناسب با همون روش ساخته میشه
    def open_input(selected_mode):

        mode.set(selected_mode)

        file_path["path"] = ""

        build_input_page()

        show_page(input_page)

    make_card(
        cards,
        "ورود دستی داده‌ها",
        "اعداد موردنظر خود را وارد کنید.",
        "شروع ورود داده",
        VIOLET,
        lambda: open_input("manual")
    )

    make_card(
        cards,
        "آپلود فایل داده",
        "فایل CSV یا Excel را انتخاب کنید.",
        "انتخاب فایل",
        BLUE,
        lambda: open_input("file")
    )

    make_card(
        cards,
        "تولید داده تصادفی",
        "تعداد و بازه داده‌ها را تعیین کنید.",
        "تولید داده",
        GREEN,
        lambda: open_input("random")
    )

    def build_input_page():

        for w in input_page.winfo_children():
            w.destroy()

        input_widgets.clear()

        hold = tk.Frame(
            input_page,
            bg=BG
        )

        hold.pack(
            fill="both",
            expand=True,
            padx=60,
            pady=25
        )

        top = tk.Frame(
            hold,
            bg=BG
        )

        top.pack(fill="x")

        make_button(
            top,
            "بازگشت",
            WHITE,
            lambda: show_page(start_page),
            width=140,
            text_color=MUTED,
            border=LINE
        ).pack(side="right")

        tk.Label(
            hold,
            text="ورود اطلاعات",
            font=(FONT, 21, "bold"),
            bg=BG,
            fg=TXT
        ).pack(
            anchor="e",
            pady=(15, 5)
        )

        tk.Label(
            hold,
            text="روش دریافت داده‌های موردنظر خود را انتخاب کنید.",
            font=(FONT, 14),
            bg=BG,
            fg=MUTED
        ).pack(
            anchor="e",
            pady=(0, 15)
        )

        tabs = tk.Frame(
            hold,
            bg=BG
        )

        tabs.pack(
            fill="x",
            pady=(0, 12)
        )

        for key, title in [
            ("random", "تولید تصادفی"),
            ("file", "از فایل"),
            ("manual", "ورود دستی")
        ]:

            active = mode.get() == key

            make_button(
                tabs,
                title,
                VIOLET if active else WHITE,
                lambda k=key: open_input(k),
                width=160,
                height=46,
                text_color=WHITE if active else MUTED,
                border=None if active else LINE
            ).pack(
                side="right",
                padx=5
            )

        bottom = tk.Frame(
            hold,
            bg=BG
        )

        bottom.pack(
            side="bottom",
            fill="x",
            pady=(15, 0)
        )

        make_button(
            bottom,
            "بارگذاری و تحلیل داده‌ها",
            VIOLET,
            submit_data,
            width=280,
            height=55
        ).pack(
            side="right"
        )


        area = tk.Frame(
            hold,
            bg=WHITE,
            highlightbackground=LINE,
            highlightthickness=1,
            height=px(320)
        )

        area.pack(
            fill="both",
            expand=True
        )

        area.pack_propagate(False)
        round_corners(area, 18)

        selected = mode.get()

        if selected == "manual":

            tk.Label(
                area,
                text="داده‌های خود را در کادر زیر وارد کنید:",
                font=(FONT, 16, "bold"),
                bg=WHITE,
                fg=TXT
            ).pack(
                anchor="e",
                padx=18,
                pady=(15, 5)
            )

            tk.Label(
                area,
                text="عدد یا متن را با فاصله، ویرگول یا خط جدید جدا کنید. هزارگان را بدون ویرگول بنویسید (1200).",
                font=(FONT, 13),
                bg=WHITE,
                fg=MUTED
            ).pack(
                anchor="e",
                padx=18
            )

            border = tk.Frame(
                area,
                bg=WHITE,
                highlightbackground=LINE,
                highlightthickness=1,
                padx=px(8),
                pady=px(8)
            )

            border.pack(
                fill="both",
                expand=True,
                padx=18,
                pady=12
            )

            entry = tk.Text(
                border,
                font=(FONT, 16, "bold"),
                bg=WHITE,
                fg=TXT,
                relief="flat",
                insertbackground=TXT,
                padx=18,
                pady=14,
                wrap="word",
                undo=True
            )

            entry.pack(
                fill="both",
                expand=True
            )

            round_corners(border)
            input_widgets["entry"] = entry
            entry.after(100, entry.focus_set)

            def paste_text(event=None):

                try:

                    clipboard_text = entry.clipboard_get()

                    if entry.tag_ranges("sel"):
                        entry.delete("sel.first", "sel.last")
                    entry.insert("insert", clipboard_text)
                    entry.after_idle(lambda: entry.event_generate("<KeyRelease>"))

                    entry.focus_set()

                except tk.TclError:
                    pass

                return "break"

            def copy_text(event=None):

                try:

                    selected_text = entry.get(
                        "sel.first",
                        "sel.last"
                    )

                    win.clipboard_clear()

                    win.clipboard_append(
                        selected_text
                    )

                except tk.TclError:
                    pass

                return "break"

            def cut_text(event=None):

                copy_text()

                try:

                    entry.delete(
                        "sel.first",
                        "sel.last"
                    )

                except tk.TclError:
                    pass

                return "break"

            def select_all(event=None):

                entry.tag_add(
                    "sel",
                    "1.0",
                    "end-1c"
                )

                entry.mark_set(
                    "insert",
                    "end-1c"
                )

                entry.see("insert")

                return "break"

            entry.bind(
                "<Control-v>",
                paste_text
            )

            entry.bind(
                "<Control-V>",
                paste_text
            )

            entry.bind(
                "<Shift-Insert>",
                paste_text
            )

            entry.bind(
                "<Control-c>",
                copy_text
            )

            entry.bind(
                "<Control-C>",
                copy_text
            )

            entry.bind(
                "<Control-x>",
                cut_text
            )

            entry.bind(
                "<Control-X>",
                cut_text
            )

            entry.bind(
                "<Control-a>",
                select_all
            )

            entry.bind(
                "<Control-A>",
                select_all
            )

            context_menu = tk.Menu(
                entry,
                tearoff=0,
                font=(FONT, 12)
            )

            context_menu.add_command(
                label="برش",
                command=cut_text
            )

            context_menu.add_command(
                label="کپی",
                command=copy_text
            )

            context_menu.add_command(
                label="چسباندن",
                command=paste_text
            )

            context_menu.add_separator()

            context_menu.add_command(
                label="انتخاب همه",
                command=select_all
            )

            def show_context_menu(event):

                entry.focus_set()

                try:

                    context_menu.tk_popup(
                        event.x_root,
                        event.y_root
                    )

                finally:

                    context_menu.grab_release()

            entry.bind(
                "<Button-3>",
                show_context_menu
            )

            count_var = tk.StringVar(
                value="تعداد داده‌ها: ۰"
            )

            #با تغییر متن تعداد عدد ها بروز میشن
            def update_count(event=None):

                text = entry.get("1.0", "end")

                try:
                    nums = [float(x) for x in text.replace("،", " ").replace(",", " ").split()]
                    if not np.all(np.isfinite(nums)):
                        count_var.set("تعداد داده‌ها: دارای مقدار نامعتبر")
                    else:
                        count_var.set(f"تعداد داده‌ها: {len(nums)}")
                except ValueError:
                    values = [x.strip() for line in text.replace("،", ",").splitlines() for x in line.split(",")]
                    count_var.set(f"تعداد داده‌ها: {sum(bool(x) for x in values)}")

            entry.bind(
                "<KeyRelease>",
                update_count,
                add="+"
            )

            tk.Label(
                area,
                textvariable=count_var,
                font=(FONT, 13),
                bg=WHITE,
                fg=MUTED
            ).pack(
                anchor="w",
                padx=18,
                pady=(0, 8)
            )

        elif selected == "random":

            tk.Label(
                area,
                text="تولید مجموعه داده تصادفی",
                font=(FONT, 18, "bold"),
                bg=WHITE,
                fg=TXT
            ).pack(
                anchor="e",
                padx=20,
                pady=(25, 20)
            )

            line = tk.Frame(
                area,
                bg=WHITE
            )

            line.pack(
                anchor="e",
                padx=20,
                pady=12
            )

            tk.Label(
                line,
                text="تعداد داده‌ها:",
                font=(FONT, 15),
                bg=WHITE,
                fg=TXT
            ).pack(
                side="right",
                padx=8
            )

            count = tk.Entry(
                line,
                width=9,
                justify="center",
                font=(FONT, 15),
                bg=WHITE,
                fg=TXT,
                bd=0,
                highlightthickness=1,
                highlightbackground=LINE,
                highlightcolor=LINE
            )

            count.pack(
                side="right",
                padx=8,
                ipady=6
            )

            count.insert(0, "50")
            count.bind("<Return>", lambda e: submit_data())
            round_corners(count, 10)
            input_widgets["count"] = count

            distribution = tk.StringVar(value="نرمال")
            selector = tk.Menubutton(
                line, textvariable=distribution, width=16, font=(FONT, 14),
                bg=WHITE, fg=TXT, activebackground=BG, activeforeground=BLUE,
                bd=0, relief="flat", cursor="hand2", highlightthickness=1,
                highlightbackground=LINE, highlightcolor=LINE, pady=6
            )
            tk.Label(selector, text="▾", font=(FONT, 12), bg=WHITE, fg=BLUE
                     ).place(x=px(10), rely=0.5, anchor="w")
            menu = tk.Menu(
                selector, tearoff=0, font=(FONT, 13), bg=WHITE, fg=TXT,
                activebackground=BLUE, activeforeground=WHITE,
                bd=1, relief="solid", activeborderwidth=0
            )
            selector.config(menu=menu)
            tk.Label(line, text="توزیع:", font=(FONT, 15), bg=WHITE, fg=TXT
                     ).pack(side="right", padx=(20, 8))
            selector.pack(side="right", padx=8)
            round_corners(selector, 10)
            input_widgets["distribution"] = distribution

            params = tk.Frame(area, bg=WHITE)
            params.pack(anchor="e", padx=20, pady=8)
            fields = []
            for key in ("first", "second"):
                label = tk.Label(params, font=(FONT, 15), bg=WHITE, fg=TXT)
                entry = tk.Entry(
                    params, width=9, justify="center", font=(FONT, 15), bg=WHITE,
                    fg=TXT, bd=0, highlightthickness=1,
                    highlightbackground=LINE, highlightcolor=LINE
                )
                entry.bind("<Return>", lambda e: submit_data())
                input_widgets[key] = entry
                fields.append((label, entry))

            def change_distribution():
                info = DISTRIBUTIONS[distribution.get()]
                for i, (label, entry) in enumerate(fields):
                    label.pack_forget()
                    entry.pack_forget()
                    if info[2 * i] is None:
                        continue
                    label.config(text=info[2 * i])
                    entry.delete(0, "end")
                    entry.insert(0, info[2 * i + 1])
                    label.pack(side="right", padx=(20, 8))
                    entry.pack(side="right", padx=8, ipady=6)

            for name in DISTRIBUTIONS:
                menu.add_radiobutton(
                    label=name, value=name, variable=distribution,
                    indicatoron=False, command=change_distribution
                )
            change_distribution()

        else:

            tk.Label(
                area,
                text="بارگذاری فایل داده‌ها",
                font=(FONT, 18, "bold"),
                bg=WHITE,
                fg=TXT
            ).pack(
                anchor="e",
                padx=20,
                pady=(25, 10)
            )

            tk.Label(
                area,
                text="فرمت‌های قابل پشتیبانی: CSV و Excel",
                font=(FONT, 14),
                bg=WHITE,
                fg=MUTED
            ).pack(
                anchor="e",
                padx=20
            )

            file_name = tk.Label(
                area,
                text="هنوز فایلی انتخاب نشده است",
                bg="#FAFBFF",
                fg=MUTED,
                font=(FONT, 15),
                padx=14,
                pady=16,
                anchor="e",
                highlightbackground=LINE,
                highlightthickness=1
            )

            file_name.pack(
                fill="x",
                padx=20,
                pady=15
            )

            round_corners(file_name, 12)
            input_widgets["file_name_label"] = file_name

            make_button(
                area,
                "انتخاب فایل",
                BLUE,
                choose_file,
                width=180,
                height=50
            ).pack(
                anchor="e",
                padx=20,
                pady=8
            )


    body = tk.Frame(
        output_page,
        bg=BG
    )

    body.pack(
        fill="both",
        expand=True,
        padx=30,
        pady=20
    )

    head = tk.Frame(
        body,
        bg=BG
    )

    head.pack(fill="x")

    make_button(
        head,
        "بازگشت",
        WHITE,
        lambda: show_page(last["page"]),
        width=140,
        text_color=MUTED,
        border=LINE
    ).pack(side="right")

    make_button(
        head,
        "دانلود گزارش PDF",
        BLUE,
        lambda: export_pdf(data_state["data"], win),
        width=190,
        height=48
    ).pack(side="left")

    tk.Label(
        head,
        text="نتایج تحلیل",
        font=(FONT, 21, "bold"),
        bg=BG,
        fg=TXT
    ).pack(
        side="right",
        padx=20
    )

    content_area = tk.Frame(
        body,
        bg=BG
    )

    content_area.pack(
        fill="both",
        expand=True,
        pady=(12, 0)
    )

    right_menu = tk.Frame(
        content_area,
        bg=BG,
        width=px(190)
    )

    right_menu.pack(
        side="right",
        fill="y",
        padx=(12, 0)
    )

    right_menu.pack_propagate(False)

    tk.Label(
        right_menu,
        text="بخش‌های تحلیل",
        font=(FONT, 16, "bold"),
        bg=BG,
        fg=TXT
    ).pack(
        anchor="e",
        pady=(5, 15),
        padx=5
    )

    pages_area = tk.Frame(
        content_area,
        bg=BG
    )

    pages_area.pack(
        side="right",
        fill="both",
        expand=True
    )

    frames = [
        ScrollableFrame(
            pages_area,
            bg=BG
        )
        for _ in TABS
    ]

    for fr in frames:

        fr.place(
            relx=0,
            rely=0,
            relwidth=1,
            relheight=1
        )

    tab_buttons = []

    built_tabs = set()

    column_bar = tk.Frame(body, bg=BG)
    current_tab = {"index": 0}

    def change_column(index):
        if index == ACTIVE:
            return
        data_state["data"] = activate(index)
        fill_tabs(current_tab["index"])

    def draw_column_bar():
        for w in column_bar.winfo_children():
            w.destroy()

        if len(DATASETS) < 2:
            column_bar.pack_forget()
            return

        column_bar.pack(fill="x", pady=(10, 0), before=content_area)

        tk.Label(column_bar, text="ستون مقدار:", font=(FONT, 12, "bold"),
                 bg=BG, fg=MUTED).pack(side="right", padx=(0, px(8)))

        names = [item["name"] for item in DATASETS]
        measure = tkfont.Font(family=FONT, size=13, weight="bold").measure
        widths = [max(px(80), measure(n) + px(28)) for n in names]

        if sum(widths) + len(names) * px(6) <= px(800):
            for i, (title, width) in enumerate(zip(names, widths)):
                active = i == ACTIVE
                make_button(
                    column_bar, title, VIOLET if active else WHITE,
                    lambda x=i: column_bar.after_idle(change_column, x),
                    width=width / SCALE, height=34,
                    text_color=WHITE if active else MUTED,
                    border=None if active else LINE
                ).pack(side="right", padx=px(3))
        else:
            box = ttk.Combobox(column_bar, values=names, state="readonly",
                               justify="right", font=(FONT, 12), width=30)
            box.current(ACTIVE)
            box.pack(side="right")
            box.bind("<<ComboboxSelected>>",
                     lambda e: column_bar.after_idle(change_column, box.current()))

    def select_tab(index):

        current_tab["index"] = index

        if index not in built_tabs:
            # برای هر تب یه تابع مخصوص هست که از طریق پیلود دیتا ها بهش میرسن
            TABS[index][1](frames[index].inner, {"data": data_state["data"]})
            built_tabs.add(index)

        for i, button in enumerate(tab_buttons):

            if i == index:

                button.configure(
                    bg=VIOLET,
                    fg=WHITE,
                    activebackground=VIOLET,
                    activeforeground=WHITE
                )

            else:

                button.configure(
                    bg=WHITE,
                    fg=MUTED,
                    activebackground=WHITE,
                    activeforeground=TXT
                )

            color = VIOLET if i == index else WHITE
            round_corners(button, 12, color, color)

        frames[index].tkraise()

        frames[index].canvas.yview_moveto(0)

    for i, (title, build) in enumerate(TABS):

        button = tk.Button(
            right_menu,
            text=title,
            font=(FONT, 13),
            bg=WHITE,
            fg=MUTED,
            activebackground=PALE,
            activeforeground=TXT,
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=10,
            pady=13,
            anchor="center",
            command=lambda x=i: select_tab(x)
        )

        button.pack(
            fill="x",
            pady=5,
            padx=3
        )

        tab_buttons.append(button)

    #ساختن دوبارخ تب ها با محتوا جدید
    def fill_tabs(index=0):

        draw_column_bar()

        built_tabs.clear()

        for fr in frames:

            close_figures(fr.inner)

            for w in fr.inner.winfo_children():
                w.destroy()

        select_tab(index)

    def on_enter(event=None):
        if input_page.winfo_ismapped():
            submit_data()

    def on_escape(event=None):
        if output_page.winfo_ismapped():
            show_page(last["page"])
        elif input_page.winfo_ismapped():
            show_page(start_page)

    win.bind("<Control-Return>", on_enter)
    win.bind("<Escape>", on_escape)

    show_page(start_page)

    win.mainloop()


if __name__ == "__main__":

    run_app()