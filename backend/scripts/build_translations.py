"""Builds locale/{uz,ru}/LC_MESSAGES/django.{po,mo} without GNU gettext (not installed on this Windows box).
Run: python scripts/build_translations.py   (equivalent of makemessages + compilemessages for our strings)
"""
import struct
from pathlib import Path

T = {
    "Account is disabled.": ("Akkaunt bloklangan.", "Аккаунт отключён."),
    "Admin": ("Administrator", "Администратор"),
    "All items are unavailable. Ask the admin to cancel the order.": (
        "Barcha mahsulotlar mavjud emas. Buyurtmani bekor qilish uchun administratorga murojaat qiling.",
        "Все товары недоступны. Попросите администратора отменить заказ."),
    "Bazaar confirmation code: %(code)s": ("Bozor tasdiqlash kodi: %(code)s", "Код подтверждения Bazaar: %(code)s"),
    "Cart token is missing.": ("Savat identifikatori yoʻq.", "Отсутствует идентификатор корзины."),
    "Collector": ("Yigʻuvchi", "Сборщик"),
    "Could not send SMS. Please try again.": ("SMS yuborib boʻlmadi. Qayta urinib koʻring.", "Не удалось отправить SMS. Попробуйте ещё раз."),
    "Courier": ("Kuryer", "Курьер"),
    "Customer": ("Mijoz", "Клиент"),
    "Delivery must be at least %(h)s hours from now.": (
        "Yetkazib berish kamida %(h)s soatdan keyin boʻlishi kerak.", "Доставка возможна не раньше чем через %(h)s ч."),
    "Delivery slot must start on the hour.": ("Yetkazish vaqti butun soatdan boshlanishi kerak.", "Слот доставки должен начинаться в начале часа."),
    "Enter a valid Uzbek phone number (+998 XX XXX XX XX).": (
        "Toʻgʻri telefon raqam kiriting (+998 XX XXX XX XX).", "Введите корректный номер телефона (+998 XX XXX XX XX)."),
    "Invalid item status.": ("Mahsulot holati notoʻgʻri.", "Неверный статус товара."),
    "Invalid quantity: minimum %(min)s, step %(step)s.": (
        "Miqdor notoʻgʻri: minimum %(min)s, qadam %(step)s.", "Неверное количество: минимум %(min)s, шаг %(step)s."),
    "Mark every item as collected or unavailable first.": (
        "Avval har bir mahsulotni yigʻilgan yoki mavjud emas deb belgilang.", "Сначала отметьте каждый товар как собранный или недоступный."),
    "Minimum order amount is %(amount)s UZS.": ("Minimal buyurtma summasi %(amount)s soʻm.", "Минимальная сумма заказа %(amount)s сум."),
    "None of the products in this order are available any more.": (
        "Bu buyurtmadagi mahsulotlarning hech biri endi mavjud emas.", "Ни один товар из этого заказа больше не доступен."),
    "Order not found.": ("Buyurtma topilmadi.", "Заказ не найден."),
    "Selected date is too far ahead.": ("Tanlangan sana juda uzoq.", "Выбранная дата слишком далеко."),
    "Selected time is outside working hours.": ("Tanlangan vaqt ish vaqtidan tashqarida.", "Выбранное время вне рабочих часов."),
    "Some products in your cart are no longer available. Please review your cart.": (
        "Savatdagi baʼzi mahsulotlar endi mavjud emas. Savatni tekshiring.", "Некоторые товары в корзине больше недоступны. Проверьте корзину."),
    "The code has expired. Request a new one.": ("Kod muddati tugagan. Yangisini soʻrang.", "Срок действия кода истёк. Запросите новый."),
    "This action is not possible in the current order status.": (
        "Bu amal buyurtmaning hozirgi holatida mumkin emas.", "Это действие невозможно в текущем статусе заказа."),
    "This order is assigned to another worker.": ("Bu buyurtma boshqa xodimga biriktirilgan.", "Этот заказ закреплён за другим сотрудником."),
    "This product is not available.": ("Bu mahsulot mavjud emas.", "Этот товар недоступен."),
    "This time slot is full. Choose another one.": ("Bu vaqt band. Boshqasini tanlang.", "Это время занято. Выберите другое."),
    "Too many code requests. Please try again later.": ("Kod soʻrovlari juda koʻp. Keyinroq urinib koʻring.", "Слишком много запросов кода. Попробуйте позже."),
    "Too many wrong attempts. Request a new code.": ("Juda koʻp xato urinish. Yangi kod soʻrang.", "Слишком много неверных попыток. Запросите новый код."),
    "Wrong code.": ("Kod notoʻgʻri.", "Неверный код."),
    "You do not have permission for this action.": ("Bu amal uchun ruxsatingiz yoʻq.", "У вас нет прав для этого действия."),
    "Your cart is empty.": ("Savatingiz boʻsh.", "Ваша корзина пуста."),
    "bunch": ("bogʻ", "пучок"), "kg": ("kg", "кг"), "liter": ("litr", "литр"), "pack": ("qadoq", "упаковка"), "piece": ("dona", "шт"),
    "Uzbek": ("Oʻzbekcha", "Узбекский"), "Russian": ("Ruscha", "Русский"), "English": ("Inglizcha", "Английский"),
}


def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def write_mo(path, catalog):
    keys = sorted(catalog)
    ids, strs = b"", b""
    offs = []
    for k in keys:
        kb, vb = k.encode(), catalog[k].encode()
        offs.append((len(ids), len(kb), len(strs), len(vb)))
        ids += kb + b"\0"
        strs += vb + b"\0"
    n = len(keys)
    kstart = 7 * 4 + 16 * n
    vstart = kstart + len(ids)
    out = struct.pack("Iiiiiii", 0x950412DE, 0, n, 28, 28 + n * 8, 0, 0)
    out += b"".join(struct.pack("ii", l, kstart + o) for o, l, _, _ in offs)
    out += b"".join(struct.pack("ii", l, vstart + o) for _, _, o, l in offs)
    path.write_bytes(out + ids + strs)


root = Path(__file__).resolve().parent.parent / "locale"
for idx, lang in enumerate(("uz", "ru")):
    d = root / lang / "LC_MESSAGES"
    d.mkdir(parents=True, exist_ok=True)
    header = f'Content-Type: text/plain; charset=UTF-8\nLanguage: {lang}\n'
    po = [f'msgid ""\nmsgstr "{esc(header)}"\n']
    cat = {"": header}
    for msgid, tr in T.items():
        po.append(f'msgid "{esc(msgid)}"\nmsgstr "{esc(tr[idx])}"\n')
        cat[msgid] = tr[idx]
    (d / "django.po").write_text("\n".join(po), encoding="utf-8")
    write_mo(d / "django.mo", cat)
print("ok")
