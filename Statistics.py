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

    # میانگین تعدیل شده (حذف 5 درصد ابتدا و انتها)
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

#%%