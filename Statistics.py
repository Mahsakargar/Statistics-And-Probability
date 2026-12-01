#%%
import numpy as np
import pandas as pd
from tkinter import Tk, filedialog

# دریافت ورودی رندوم در بازه دلخواه کاربر
def vr():

    size1 = int(input("تعداد اعداد را وارد کنید: "))
    vr1 = int(input("تا چه عددی باشد: "))

    vr11 = np.random.randint(vr1, size=size1)

    print("مقادیر انتخاب شده:", vr11)

    return vr11


# دریافت ورودی از کاربر
def vk():

    vk1 = input("عددها را با یک فاصله بینشان وارد کنید: ")

    vk1 = np.array([int(x) for x in vk1.split()])

    print("مقادیر وارد شده:", vk1)

    return vk1


# دریافت اطلاعات از فایل
def vf():

    root = Tk()
    root.withdraw()

    root.attributes("-topmost", True)
    root.update()

    file = filedialog.askopenfilename(
        parent=root,
        title="انتخاب فایل",
        filetypes=[
            ("Excel Files", "*.xlsx *.xls"),
            ("CSV Files", "*.csv")
        ]
    )

    root.destroy()

    if file:
        if file.lower().endswith(".csv"):
            data = pd.read_csv(file)
        else:
            data = pd.read_excel(file)

        vf1 = data.select_dtypes(include=np.number).to_numpy().flatten()
        print("مقادیر وارد شده:")
        print(vf1)

        return vf1

    else:
        print("فایلی انتخاب نشد!")
        return None

# جدول فراوانی
def tf(data):

    data = np.array(data)

    # فراوانی مطلق
    values, fa = np.unique(data, return_counts=True)

    # فراوانی نسبی
    fr = fa / len(data)

    # فراوانی تجمعی
    fac = np.cumsum(fa)

    # فراوانی نسبی تجمعی
    frc = np.cumsum(fr)

    # نمایش جدول
    print("\nجدول فراوانی")
    print("مقدار\tفراوانی مطلق\tفراوانی نسبی\tفراوانی تجمعی\tفراوانی نسبی تجمعی")

    for i in range(len(values)):
        print(values[i], "\t", fa[i], "\t\t", 
              round(fr[i], 4), "\t\t",
              fac[i], "\t\t",
              round(frc[i], 4))

    return values, fa, fr, fac, frc

# کمترین بیشترین و شاخص‌های مرکزی
def mk(data):

    data = np.array(data)

    # کمترین و بیشترین مقدار
    min1 = np.min(data)
    max1 = np.max(data)

    # میانگین
    mean1 = np.mean(data)

    # میانه
    median1 = np.median(data)

    # مد
    values, counts = np.unique(data, return_counts=True)
    mode1 = values[counts == np.max(counts)]

    # میانگین تعدیل شده
    sort1 = np.sort(data)

    k = int(len(data) * 0.05)

    if k > 0:
        trim1 = sort1[k:-k]
    else:
        trim1 = sort1

    trim_mean = np.mean(trim1)

    # نمایش نتایج
    print("\nشاخص‌های مرکزی")
    print("کمترین مقدار:", min1)
    print("بیشترین مقدار:", max1)
    print("میانگین:", mean1)
    print("میانه:", median1)
    print("مد:", mode1)
    print("میانگین تعدیل شده:", trim_mean)

    return min1, max1, mean1, median1, mode1, trim_mean

# واریانس، انحراف معیار و شاخص‌های پراکندگی
def vp(data):

    data = np.array(data)

    if len(data) == 0:
        print("داده‌ای برای محاسبه وجود ندارد!")
        return None

    # واریانس و نحراف معیار جامعه
    var1 = np.var(data, ddof=0)
    std1 = np.sqrt(var1)

    # واریانس و انحراف معیار نمونه
    if len(data) > 1:
        var2 = np.var(data, ddof=1)
        std2 = np.sqrt(var2)
    else:
        var2 = None
        std2 = None

    # دامنه تغییرات
    range1 = np.max(data) - np.min(data)

    # دامنه میان چارکی
    q1 = np.percentile(data, 25)
    q3 = np.percentile(data, 75)
    iqr = q3 - q1

    # ضریب تغییرات
    mean1 = np.mean(data)

    if mean1 != 0:
        cv1 = (std1 / mean1) * 100

        if std2 is not None:
            cv2 = (std2 / mean1) * 100
        else:
            cv2 = None
    else:
        cv1 = None
        cv2 = None

    # نمایش نتایج
    print("\nشاخص‌های پراکندگی")
    print(f"واریانس جامعه: {var1:.2f}")
    print(f"واریانس نمونه: {var2:.2f}")
    print(f"انحراف معیار جامعه: {std1:.2f}")
    print(f"انحراف معیار نمونه: {std2:.2f}")
    print(f"دامنه تغییرات: {range1:.2f}")
    print(f"چارک اول: {q1:.2f}")
    print(f"چارک سوم: {q3:.2f}")
    print(f"دامنه میان چارکی: {iqr:.2f}")
    print(f"ضریب تغییرات جامعه: {cv1:.2f}")
    print(f"ضریب تغییرات نمونه: {cv2:.2f}")

    return var1, var2, std1, std2, range1, q1, q3, iqr, cv1, cv2

# برنامه اصلی
cho = int(input(
    "جهت دریافت ورودی رندوم عدد 1، "
    "جهت وارد کردن مقادیر دلخواه عدد 2 و "
    "جهت دریافت فایل عدد 3 را وارد کنید: "
))

if cho == 1:
    data = vr()

elif cho == 2:
    data = vk()

elif cho == 3:
    data = vf()

else:
    print("ورودی نامعتبر!")
    data = None

if data is not None:
    tf(data)
    mk(data)
    vp(data)

#%%