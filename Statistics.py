import os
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
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import tempfile
from functools import lru_cache
from datetime import datetime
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
    ("bar", "نمودار میله‌ای"),
    ("pie", "نمودار دایره‌ای"),
    ("hist", "هیستوگرام و منحنی نرمال"),
    ("box", "نمودار جعبه‌ای"),
    ("stem", "نمودار شاخه و برگ"),
    ("kde", "منحنی چگالی"),
    ("poly", "چندضلعی فراوانی"),
    ("spider", "نمودار راداری"),
    ("matrix", "ماتریس پراکنش"),
    ("scatter", "نمودار پراکنش گروهی"),
    ("area", "نمودار مساحتی"),
    ("line", "نمودار خطی"),
    ("dot", "نمودار نقطه‌ای"),
    ("bubble", "نمودار حبابی")
]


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


def vr(size1, low1, high1):

    if size1 <= 0:
        raise ValueError(
            "تعداد داده‌ها باید مثبت باشد."
        )

    if low1 > high1:
        raise ValueError(
            "حد پایین بازه نباید از حد بالا بیشتر باشد."
        )

    return np.random.randint(
        low1,
        high1 + 1,
        size=size1
    )


# تبدیل ورودی دستی کاربر به آرایه عددی
def vk(values_text):

    values_text = values_text.replace(",", " ")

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


# خواندن داده‌های عددی از فایل CSV یا Excel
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


def choose_columns(parent, columns, names):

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

    set_count(1)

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


# محاسبه فراوانی مطلق، نسبی و تجمعی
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


# محاسبه شاخص‌های مرکزی
def mk(data):

    data = np.asarray(
        data,
        dtype=float
    )

    if len(data) == 0:
        raise ValueError(
            "مجموعه داده خالی است."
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
    if max_count == 1:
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


# محاسبه شاخص‌های پراکندگی
def vp(data):

    data = np.asarray(
        data,
        dtype=float
    )

    if len(data) == 0:
        raise ValueError(
            "مجموعه داده خالی است."
        )

    var1 = np.var(
        data,
        ddof=0
    )

    std1 = np.sqrt(var1)

    if len(data) > 1:

        var2 = np.var(
            data,
            ddof=1
        )

        std2 = np.sqrt(var2)

    else:
        var2 = None
        std2 = None

    range1 = np.max(data) - np.min(data)

    # چارک اول و سوم برای محاسبه IQR استفاده میشون
    q1, q3 = np.percentile(
        data,
        [25, 75],
        method="linear"
    )

    iqr = q3 - q1

    mean1 = np.mean(data)

    # اگر میانگین صفر باشد، ضریب تغییرات قابل محاسبه نیست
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


# محاسبه چارک‌ها و دهک‌ها
def mp(data):

    sorted_data = np.sort(data)

    q1, q2, q3 = np.percentile(
        sorted_data,
        [25, 50, 75],
        method="linear"
    )

    # دهک‌ها در نقاط 10، 20، ...، 90 درصد قرار دارن
    deciles = np.percentile(
        sorted_data,
        np.arange(10, 100, 10),
        method="linear"
    )

    return q1, q2, q3, deciles


# محاسبه چولگی و کشیدگی توزیع
def sh(data):

    data = np.asarray(
        data,
        dtype=float
    )

    mean1 = np.mean(data)
    std1 = np.std(data)

    if std1 == 0:
        return None

    # اول داده‌ها رو استاندارد می‌کنیم تا محاسبه چولگی و کشیدگی راحت تر باشه
    standardized = (
        (data - mean1) / std1
    )

    skewness = np.mean(
        standardized ** 3
    )

    kurtosis = np.mean(
        standardized ** 4
    )

    excess = kurtosis - 3

    return (
        skewness,
        kurtosis,
        excess
    )


# تبدیل مقادیر چولگی و کشیدگی به توضیحات قابل نمایش
def describe_shape(data):

    shape = sh(data)

    if shape is None:
        return None

    skew, kurt, excess = shape

    # تعیین جهت چولگی
    if skew > 0:
        side = "راست (مثبت)"
    elif skew < 0:
        side = "چپ (منفی)"
    else:
        side = "بدون چولگی"

    # تعیین شدت چولگی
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

    # تفسیر کشیدگی
    if excess > 0.5:
        ku_text = "کشیدگی بیشتر از توزیع نرمال است."

    elif excess < -0.5:
        ku_text = "کشیدگی کمتر از توزیع نرمال است."

    else:
        ku_text = "کشیدگی نزدیک به توزیع نرمال است."

    # بررسی تقریبی شباهت به توزیع نرمال
    normal = (
        abs(skew) < 0.5
        and abs(excess) < 1
    )

    # نتیجه نهایی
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

    if value.is_integer():
        return str(int(value))

    return f"{value:.2f}"


def mode_text(mode):

    if isinstance(mode, str):
        return mode

    return "، ".join(
        fmt(x) for x in mode
    )


GROUPS = None
NO_GROUP = "بدون دسته‌بندی"
TABLE = None
EXTRA_CHARTS = ("spider", "matrix", "scatter", "area", "line", "dot", "bubble")


def chart_text(value):
    major, minor = matplotlib.__version__.split(".")[:2]

    if (int(major), int(minor)) >= (3, 11):
        return str(value)

    return rtl(value)


def group_totals(table, categories, value_columns):
    keys = [table[column].astype("string").str.strip() for column in categories]

    if value_columns:
        numbers = table[value_columns].apply(pd.to_numeric, errors="coerce")
        amounts = numbers.sum(axis=1, min_count=1)
    else:
        amounts = pd.Series(1, index=table.index)

    valid = amounts.notna()

    for key in keys:
        valid &= key.notna() & (key != "").fillna(False)

    totals = amounts[valid].groupby([key[valid] for key in keys]).sum()

    if len(keys) == 1:
        totals = totals.sort_values(ascending=False)

    values = totals.to_numpy(dtype=float)

    if not np.all(np.isfinite(values)) or np.any(values < 0):
        raise ValueError(
            "جمع مقدار هر دسته باید عددی معتبر و نامنفی باشد."
        )

    names = [
        " / ".join(map(str, name)) if isinstance(name, tuple) else str(name)
        for name in totals.index
    ]

    return names, values


# ساخت برچسب طبقه‌ها به‌طوری که هیچ عدد مرزی در دو طبقه نوشته نشود
def class_labels(data, bounds, chart=False):
    data = np.asarray(data, dtype=float)
    bounds = np.asarray(bounds, dtype=float)

    if data.min() == data.max():
        return [fmt(data[0])]

    # برای داده‌های صحیح: 0 تا 14 ، 15 تا 28 ، ...
    if np.all(data == np.floor(data)):
        starts = np.ceil(bounds[:-1])
        ends = np.ceil(bounds[1:]) - 1
        ends[-1] = np.floor(bounds[-1])

        if np.all(starts <= ends):
            sep = "–" if chart else " تا "
            return [
                fmt(a) if a == b else f"{fmt(a)}{sep}{fmt(b)}"
                for a, b in zip(starts, ends)
            ]

    # برای داده‌های اعشاری: آن‌قدر رقم اعشار که گرد کردن، فراوانی‌ها را جابه‌جا نکند
    counts = np.histogram(data, bounds)[0]

    for digits in range(2, 13):
        edges = np.round(bounds, digits)

        if np.all(np.diff(edges) > 0) and np.array_equal(
            np.histogram(data, edges)[0], counts
        ):
            break
    else:
        edges, digits = bounds, 12

    text = [f"{e:.{digits}f}".rstrip("0").rstrip(".") for e in edges]
    last = len(text) - 2
    labels = []

    for i, (a, b) in enumerate(zip(text[:-1], text[1:])):
        if chart:
            labels.append(f"[{a}, {b}{']' if i == last else ')'}")
        else:
            labels.append(f"{a} تا {b}" if i == last else f"{a} تا کمتر از {b}")

    return labels


def class_rows(data):
    bounds, counts = make_classes(data)
    labels = class_labels(data, bounds)
    running = np.cumsum(counts)
    n = len(data)

    return [
        (
            labels[i],
            int(counts[i]),
            f"{counts[i] / n:.3f}",
            int(running[i]),
            f"{running[i] / n:.3f}"
        )
        for i in range(len(counts))
    ]


def frequency_rows(data):

    if GROUPS is not None:
        _, names, totals = GROUPS
        total = totals.sum() or 1
        running = np.cumsum(totals)

        return [
            (
                name,
                fmt(value),
                f"{value / total:.3f}",
                fmt(acc),
                f"{acc / total:.3f}"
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


# تعیین تعداد طبقات و مرز هر طبقه برای گروه‌بندی داده‌ها
def make_classes(data):

    n = len(data)

    lo = np.min(data)
    hi = np.max(data)

    if lo == hi:
        return [lo - 0.5, hi + 0.5], [n]

    # فرمول استرجس تعداد طبقات پیشنهادی را مشخص می‌کند
    k = min(
        15,
        max(3, int(np.ceil(1 + np.log2(n))))
    )

    counts, bounds = np.histogram(
        data,
        bins=k
    )

    return bounds, counts


# انتخاب برچسب‌های مناسب برای نمودار دایره‌ای
def make_categories(data):

    values, counts = np.unique(
        data,
        return_counts=True
    )

    if len(values) <= 10:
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
    order = np.argsort(-totals, kind="stable")[:15]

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
                small.hist(frame.iloc[:, col], bins="auto", color="#A9C1F5")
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
        values = np.percentile(data, np.arange(10, 100, 10))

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
            ax.set_xticklabels(labels, rotation=35, ha="right")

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
            edges = np.percentile(y, [25, 50, 75])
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
        ax.set_xlabel(x_name, fontsize=10)
        ax.set_ylabel(y_name, fontsize=10)

    ax.grid(alpha=0.16, linestyle="--", linewidth=0.7)
    ax.tick_params(labelsize=9, colors=MUTED)

    for spine in ax.spines.values():
        spine.set_color(LINE)


# رسم نمودار شاخه و برگ؛ برگ رقم آخر هر عدد و شاخه رقم‌های قبل از آن است
def draw_stem(ax, data):
    data = np.sort(data)
    span = np.ptp(data) or abs(data[0]) or 1
    power = int(np.floor(np.log10(span))) - 2

    # برای داده‌های صحیح، واحد برگ کمتر از یک نمی‌شود
    if np.all(data == np.round(data)):
        power = max(power, 0)

    while True:
        unit = 10.0 ** power
        # رقم‌های بعد از برگ حذف (بریده) می‌شوند، نه گرد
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

    for n, line in enumerate(lines):
        ax.text(
            0.05,
            1 - (n + 0.5) * step,
            line,
            family="monospace",
            fontsize=size,
            color=TXT,
            va="center",
            transform=ax.transAxes
        )


def draw_charts(ax, kind, data, pie_radius=1.0):

    data = np.asarray(
        data,
        dtype=float
    )


    if kind in EXTRA_CHARTS:
        draw_extra(ax, kind, data)
        return

    if kind == "stem":
        draw_stem(ax, data)
        return

    if GROUPS is not None and kind in ("bar", "pie"):
        _, names, totals = GROUPS
        order = np.argsort(-totals, kind="stable")
        names = [names[i] for i in order]
        totals = totals[order]
        limit = 15 if kind == "bar" else 10
        labels = [chart_text(name) for name in names[:limit]]
        values = list(totals[:limit])

        if len(names) > limit:
            labels.append(chart_text("سایر"))
            values.append(totals[limit:].sum())

        if kind == "bar":
            ax.bar(range(len(values)), values, color=BLUE, edgecolor=WHITE)
            ax.set_xticks(range(len(values)))
            ax.set_xticklabels(labels, rotation=35, ha="right")
            ax.tick_params(labelsize=9, colors=MUTED)
        else:
            ax.pie(
                values,
                labels=labels,
                colors=PIE[:len(values)],
                autopct="%1.1f%%",
                startangle=90,
                radius=pie_radius,
                textprops={"fontsize": 9}
            )

        return

    if kind == "bar":

        vals, counts = np.unique(
            data,
            return_counts=True
        )

        if len(vals) > 18:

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

        mask = counts > 0

        ax.pie(
            counts[mask],
            labels=np.array(labels)[mask],
            colors=PIE[:len(counts[mask])],
            autopct="%1.1f%%",
            startangle=90,
            radius=pie_radius,
            textprops={"fontsize": 9}
        )

    elif kind == "hist":

        counts, edges, _ = ax.hist(
            data,
            bins="auto",
            color="#A9C1F5",
            edgecolor=WHITE,
            alpha=0.9
        )

        mean = np.mean(data)
        median = np.median(data)
        std = np.std(data)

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

        ax.boxplot(
            data,
            orientation="horizontal",
            patch_artist=True,
            showmeans=True,
            showfliers=True,
            whis=1.5,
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
                    np.mean(data),
                    color=RED,
                    linestyle="--",
                    label="Mean"
                )

                ax.axvline(
                    np.median(data),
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
            bins="auto"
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

    hold = new_holder(parent)

    min1, max1, mean1, median1, mode1, trim = mk(data)

    heading(
        hold,
        "کمترین و بیشترین مقدار"
    )

    box_grid(
        hold,
        [
            ("تعداد داده‌ها", str(len(data))),
            ("کمترین مقدار", fmt(min1)),
            ("بیشترین مقدار", fmt(max1))
        ],
        3
    ).pack(fill="x")

    heading(
        hold,
        "شاخص‌های مرکزی"
    )

    box_grid(
        hold,
        [
            ("میانگین", fmt(mean1)),
            ("میانه", fmt(median1)),
            ("مد", mode_text(mode1)),
            ("میانگین تعدیل‌شده ۵٪", fmt(trim))
        ],
        4
    ).pack(fill="x")

    heading(
        hold,
        "جدول فراوانی"
    )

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

    ids = (
        "rcf",
        "cf",
        "rf",
        "f",
        "v"
    )

    names = (
        "فراوانی نسبی تجمعی",
        "فراوانی تجمعی",
        "فراوانی نسبی",
        "فراوانی مطلق",
        GROUPS[0] if GROUPS else "مقدار"
    )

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
            width=px(300) if GROUPS and i == "v" else px(140)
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

    for row in frequency_rows(data):

        table.insert(
            "",
            "end",
            values=tuple(reversed(row))
        )


def tab_spread_position(parent, payload):

    data = payload["data"]

    hold = new_holder(parent)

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

    data = payload["data"]

    hold = new_holder(parent)

    shape = describe_shape(data)

    heading(
        hold,
        "شاخص‌های شکل توزیع"
    )

    if shape is None:

        note(
            hold,
            "همه داده‌ها برابرند؛ چولگی و کشیدگی قابل محاسبه نیست."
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

    canvas.draw()

    canvas.get_tk_widget().pack(
        fill="both",
        expand=True,
        pady=5
    )


def tab_plots(parent, payload):

    data = payload["data"]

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

    for i in range((len(CHARTS) + 1) // 2):

        hold.rowconfigure(
            i,
            weight=1,
            uniform="ch"
        )

    for i, (kind, title) in enumerate(CHARTS):

        r = i // 2
        c = 1 - (i % 2)

        card = tk.Frame(
            hold,
            bg=WHITE,
            highlightbackground=LINE,
            highlightthickness=1
        )

        card.grid(
            row=r,
            column=c,
            sticky="nsew",
            padx=6,
            pady=6
        )

        tk.Label(
            card,
            text=title,
            font=(FONT, 14),
            bg=WHITE,
            fg=TXT
        ).pack(
            anchor="e",
            padx=10,
            pady=(8, 0)
        )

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

        canvas.draw()

        canvas.get_tk_widget().pack(
            fill="both",
            expand=True,
            padx=px(8),
            pady=px(8)
        )

        round_corners(card)


TABS = [
    ("شاخص‌های توصیفی", tab_basic),
    ("پراکندگی و موقعیت", tab_spread_position),
    ("شکل توزیع", tab_shape),
    ("مصورسازی", tab_plots)
]


def rtl(value):
    value = str(value)
    if arabic_reshaper is not None and get_display is not None:
        return get_display(arabic_reshaper.reshape(value))
    return value


def export_pdf(data, parent):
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

    output_path = filedialog.asksaveasfilename(
        parent=parent,
        title="ذخیره گزارش آماری",
        defaultextension=".pdf",
        filetypes=[("PDF", "*.pdf")],
        initialfile="Statistics_Report.pdf"
    )

    if not output_path:
        return

    font_candidates = [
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

        min1, max1, mean1, median1, mode1, trimmed_mean = mk(data)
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
        ) = vp(data)

        q1, q2, q3, deciles = mp(data)
        shape = describe_shape(data)

        story = []

        story.extend([
            Spacer(1, 3.0 * cm),
            para("Statistics", title_style),
            para("گزارش جامع آمار توصیفی", title_style),
            para("Descriptive Statistics Toolkit", subtitle_style),
            Spacer(1, 1.2 * cm),
            para(f"تاریخ تهیه گزارش: {datetime.now().strftime('%Y/%m/%d - %H:%M')}", subtitle_style),
            Spacer(1, 0.5 * cm),
            para(f"تعداد مشاهدات: {len(data)}", subtitle_style),
            Spacer(1, 0.3 * cm),
            para(f"تعداد مقادیر متمایز: {len(np.unique(data))}", subtitle_style),
            PageBreak()
        ])

        story.extend(section("۱. معرفی مجموعه داده و شاخص‌های مرکزی"))
        story.append(para(
            f"این گزارش بر اساس {len(data)} مشاهده عددی تهیه شده است. "
            f"کمترین مقدار داده‌ها {fmt(min1)} و بیشترین مقدار آن‌ها {fmt(max1)} است."
        ))
        story.append(Spacer(1, 8))
        story.append(make_table(
            ["شاخص", "مقدار"],
            [
                ("تعداد مشاهدات", str(len(data))),
                ("کمترین مقدار", fmt(min1)),
                ("بیشترین مقدار", fmt(max1)),
                ("میانگین", fmt(mean1)),
                ("میانه", fmt(median1)),
                ("مد", mode_text(mode1)),
                ("میانگین تعدیل‌شده ۵٪", fmt(trimmed_mean))
            ],
            [8 * cm, 8 * cm]
        ))

        story.extend(section("۲. جدول توزیع فراوانی"))
        grouped = len(data) > 30
        frequency = class_rows(data) if grouped else frequency_rows(data)
        story.append(make_table(
            [
                "طبقه" if grouped else (GROUPS[0] if GROUPS else "مقدار"),
                "فراوانی مطلق",
                "فراوانی نسبی",
                "فراوانی تجمعی",
                "فراوانی نسبی تجمعی"
            ],
            frequency,
            [3.0 * cm, 2.6 * cm, 2.6 * cm, 3.0 * cm, 5.2 * cm]
        ))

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
                "تمام داده‌ها برابر هستند؛ بنابراین چولگی و کشیدگی قابل محاسبه نیست."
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
        story.extend(section("۷. نمودارهای آماری"))

        with tempfile.TemporaryDirectory() as temp_dir:
            for index, (kind, chart_title) in enumerate(CHARTS):
                if index > 0 and index % 2 == 0:
                    story.append(PageBreak())

                fig, ax = plt.subplots(figsize=(8.5, 5.15), dpi=150)
                fig.patch.set_facecolor("white")
                draw_charts(ax, kind, data, pie_radius=1.18 if kind == "pie" else 1.0)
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
                    width=17 * cm,
                    height=10.3 * cm,
                    kind="proportional"
                )
                chart_image.hAlign = "CENTER"
                story.append(chart_image)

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

        messagebox.showinfo(
            "گزارش آماده شد",
            f"گزارش PDF با موفقیت ذخیره شد:\n{output_path}",
            parent=parent
        )

    except Exception as error:
        messagebox.showerror(
            "خطا در تهیه گزارش PDF",
            str(error),
            parent=parent
        )


def run_app():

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

        global GROUPS, TABLE

        groups = None

        source = None

        selected = mode.get()

        if selected == "manual":

            nums = vk(
                input_widgets["entry"].get(
                    "1.0",
                    "end"
                ).strip()
            )

        elif selected == "random":

            try:

                count = int(
                    input_widgets["count"].get()
                )

                maximum = int(
                    input_widgets["maximum"].get()
                )

                minimum = int(
                    input_widgets["minimum"].get()
                )

            except ValueError:

                raise ValueError(
                    "تعداد داده‌ها و حدود بازه باید عدد صحیح باشند."
                )

            nums = vr(
                count,
                minimum,
                maximum
            )

        else:

            table, numeric = vf(
                file_path["path"]
            )

            names = list(numeric)
            choice = ([], names)

            if len(table.columns) > 1:
                choice = choose_columns(win, list(table.columns), names)

            if choice is None:
                return None

            categories, selected = choice if len(table.columns) > 1 else ([], names)

            source = (
                table[selected].apply(pd.to_numeric, errors="coerce"),
                table[categories[0]] if categories else None
            )

            if categories:
                labels, nums = group_totals(table, categories, selected)
                groups = (" / ".join(categories), labels, nums)

            elif selected:
                nums = np.concatenate(
                    [numeric[name] for name in selected]
                )

            else:
                raise ValueError(
                    "در فایل انتخاب‌شده ستون عددی پیدا نشد."
                )

        nums = np.asarray(
            nums,
            dtype=float
        )

        if not np.all(np.isfinite(nums)):

            raise ValueError(
                "داده‌ها دارای مقادیر نامعتبر NaN یا Inf هستند."
            )

        if len(nums) < 2:

            raise ValueError(
                "حداقل دو داده عددی معتبر وارد کنید."
            )


        GROUPS = groups
        TABLE = source

        return nums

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
                text="هر عدد را با فاصله یا ویرگول از عدد بعدی جدا کنید.",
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

                text = entry.get(
                    "1.0",
                    "end"
                ).replace(",", " ")

                try:

                    nums = [
                        float(x)
                        for x in text.split()
                    ]

                    if not np.all(np.isfinite(nums)):

                        count_var.set(
                            "تعداد داده‌ها: دارای مقدار نامعتبر"
                        )

                    else:

                        count_var.set(
                            f"تعداد داده‌ها: {len(nums)}"
                        )

                except ValueError:

                    count_var.set(
                        "تعداد داده‌ها: نامعتبر"
                    )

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

            tk.Label(
                line,
                text="حد پایین بازه:",
                font=(FONT, 15),
                bg=WHITE,
                fg=TXT
            ).pack(
                side="right",
                padx=(20, 8)
            )

            minimum = tk.Entry(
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

            minimum.pack(
                side="right",
                padx=8,
                ipady=6
            )

            tk.Label(
                line,
                text="حد بالای بازه:",
                font=(FONT, 15),
                bg=WHITE,
                fg=TXT
            ).pack(
                side="right",
                padx=(20, 8)
            )

            maximum = tk.Entry(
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

            maximum.pack(
                side="right",
                padx=8,
                ipady=6
            )

            count.insert(0, "50")
            maximum.insert(0, "100")
            minimum.insert(0, "0")
            minimum.bind("<Return>", lambda e: submit_data())
            count.bind("<Return>", lambda e: submit_data())
            maximum.bind("<Return>", lambda e: submit_data())
            round_corners(count, 10)
            round_corners(maximum, 10)
            round_corners(minimum, 10)
            input_widgets["minimum"] = minimum
            input_widgets["count"] = count
            input_widgets["maximum"] = maximum

            tk.Label(
                area,
                text="اعداد به صورت تصادفی بین حد پایین و حد بالای انتخاب‌شده تولید می‌شوند.",
                font=(FONT, 13),
                bg=WHITE,
                fg=MUTED
            ).pack(
                anchor="e",
                padx=20,
                pady=15
            )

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

    def select_tab(index):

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
    def fill_tabs():

        built_tabs.clear()

        for fr in frames:

            close_figures(fr.inner)

            for w in fr.inner.winfo_children():
                w.destroy()

        select_tab(0)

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