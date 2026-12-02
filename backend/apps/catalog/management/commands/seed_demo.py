from decimal import Decimal as D

from django.core.management.base import BaseCommand

from apps.accounts.models import User
from apps.catalog.models import Bazaar, Category, Product
from apps.delivery.models import DeliverySettings

# (emoji, uz, ru, en)
CATEGORIES = {
    "veg": ("🥬", "Sabzavotlar", "Овощи", "Vegetables"),
    "fruit": ("🍎", "Mevalar", "Фрукты", "Fruits"),
    "meat": ("🥩", "Goʻsht", "Мясо", "Meat"),
    "dairy": ("🥛", "Sut mahsulotlari", "Молочные продукты", "Dairy"),
    "bread": ("🍞", "Non va unlar", "Хлеб и мука", "Bread & flour"),
    "dry": ("🥜", "Quruq meva va ziravor", "Сухофрукты и специи", "Dried fruit & spices"),
    "clean": ("🧽", "Tozalash vositalari", "Чистящие средства", "Cleaning"),
}

# cat, emoji, uz, ru, en, price, unit, step, min
PRODUCTS = [
    ("veg", "🍅", "Pomidor", "Помидоры", "Tomatoes", 14000, "kg", "0.5", "0.5"),
    ("veg", "🥒", "Bodring", "Огурцы", "Cucumbers", 10000, "kg", "0.5", "0.5"),
    ("veg", "🥔", "Kartoshka", "Картофель", "Potatoes", 6000, "kg", "0.5", "1"),
    ("veg", "🧅", "Piyoz", "Лук", "Onions", 4000, "kg", "0.5", "1"),
    ("veg", "🥕", "Sabzi", "Морковь", "Carrots", 5000, "kg", "0.5", "1"),
    ("veg", "🌿", "Ukrop", "Укроп", "Dill", 3000, "bunch", "1", "1"),
    ("veg", "🌿", "Kashnich", "Кинза", "Cilantro", "3000", "bunch", "1", "1"),
    ("veg", "🫑", "Bolgar qalampiri", "Болгарский перец", "Bell pepper", 16000, "kg", "0.5", "0.5"),
    ("fruit", "🍎", "Olma", "Яблоки", "Apples", 12000, "kg", "0.5", "1"),
    ("fruit", "🍌", "Banan", "Бананы", "Bananas", 17000, "kg", "0.5", "1"),
    ("fruit", "🍊", "Mandarin", "Мандарины", "Tangerines", 15000, "kg", "0.5", "1"),
    ("fruit", "🍇", "Uzum", "Виноград", "Grapes", 20000, "kg", "0.5", "0.5"),
    ("fruit", "🍉", "Tarvuz", "Арбуз", "Watermelon", 3500, "kg", "1", "3"),
    ("meat", "🥩", "Mol goʻshti", "Говядина", "Beef", 95000, "kg", "0.5", "0.5"),
    ("meat", "🍗", "Tovuq goʻshti", "Курица", "Chicken", 38000, "kg", "0.5", "1"),
    ("meat", "🐑", "Qoʻy goʻshti", "Баранина", "Lamb", 105000, "kg", "0.5", "0.5"),
    ("dairy", "🥛", "Sut", "Молоко", "Milk", 11000, "liter", "1", "1"),
    ("dairy", "🧀", "Qatiq", "Катык", "Qatiq (yogurt)", 9000, "liter", "0.5", "0.5"),
    ("dairy", "🥚", "Tuxum (10 dona)", "Яйца (10 шт)", "Eggs (10)", 20000, "pack", "1", "1"),
    ("dairy", "🧈", "Sariyogʻ", "Сливочное масло", "Butter", 18000, "piece", "1", "1"),
    ("bread", "🍞", "Non (patir)", "Лепёшка (патыр)", "Flatbread (patir)", 5000, "piece", "1", "1"),
    ("bread", "🌾", "Un (2 kg)", "Мука (2 кг)", "Flour (2 kg)", 18000, "pack", "1", "1"),
    ("dry", "🍇", "Mayiz", "Изюм", "Raisins", 55000, "kg", "0.1", "0.2"),
    ("dry", "🥜", "Yongʻoq", "Грецкий орех", "Walnuts", 70000, "kg", "0.1", "0.2"),
    ("dry", "🌶", "Zira", "Зира", "Cumin", 8000, "pack", "1", "1"),
    ("clean", "🧼", "Kir yuvish kukuni (3 kg)", "Стиральный порошок (3 кг)", "Laundry powder (3 kg)", 48000, "pack", "1", "1"),
    ("clean", "🧴", "Idish yuvish vositasi", "Средство для посуды", "Dish soap", 14000, "piece", "1", "1"),
    ("clean", "🧻", "Hojatxona qogʻozi (8 dona)", "Туалетная бумага (8 шт)", "Toilet paper (8)", 22000, "pack", "1", "1"),
]


class Command(BaseCommand):
    help = "Create sample bazaar, categories, products, delivery settings and demo users"

    def handle(self, *args, **opts):
        bazaar, _c = Bazaar.objects.get_or_create(name="Chorsu bozori")
        cats = {}
        for i, (key, (emoji, uz, ru, en)) in enumerate(CATEGORIES.items()):
            cat, _c = Category.objects.update_or_create(
                name_uz=uz, defaults={"icon": emoji, "order": i, "name_ru": ru, "name_en": en, "is_active": True})
            cats[key] = cat
        for key, emoji, uz, ru, en, price, unit, step, mn in PRODUCTS:
            Product.objects.update_or_create(
                name_uz=uz,
                defaults=dict(bazaar=bazaar, category=cats[key], emoji=emoji, name_ru=ru, name_en=en, price=int(price),
                              unit=unit, step=D(step), min_qty=D(mn), is_active=True),
            )
        DeliverySettings.load()
        users = [
            ("+998900000000", "admin", "Admin", True),
            ("+998900000001", "collector", "Collector Demo", False),
            ("+998900000002", "courier", "Courier Demo", False),
            ("+998900000003", "customer", "Customer Demo", False),
        ]
        for phone, role, name, su in users:
            u, created = User.objects.get_or_create(phone=phone, defaults={"role": role, "name": name})
            if created or u.role != role:
                u.role, u.name = role, name
            if su:
                u.is_staff = u.is_superuser = True
                u.set_password("admin12345")
            u.save()
        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(CATEGORIES)} categories, {len(PRODUCTS)} products. "
            "Demo phones: admin +998900000000 (pw admin12345), collector ...01, courier ...02, customer ...03 "
            "(log in with the OTP printed to the console)."))
