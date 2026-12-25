CRITERIA = [
    "Производительность",
    "Стоимость",
    "Объём ОЗУ",
    "Объём SSD",
    "Энергоэффективность",
    "Модернизация",
]

PRODUCTS = [
    {"id": 1, "name": "Офисный старт", "price": 45000,
     "cpu": "AMD Ryzen 5 5600G", "gpu": "Встроенная Radeon Vega 7",
     "ram_gb": 16, "ssd_gb": 512, "power_w": 300, "scores": [3, 9, 5, 4, 9, 4]},

    {"id": 2, "name": "Учебный универсал", "price": 62000,
     "cpu": "Intel Core i3-12100", "gpu": "GeForce GTX 1650",
     "ram_gb": 16, "ssd_gb": 512, "power_w": 350, "scores": [4, 8, 5, 4, 8, 5]},

    {"id": 3, "name": "Бюджетный игровой", "price": 72000,
     "cpu": "Intel Core i3-12100F", "gpu": "Radeon RX 6600",
     "ram_gb": 16, "ssd_gb": 512, "power_w": 450, "scores": [6, 8, 5, 4, 7, 5]},

    {"id": 4, "name": "Домашний мультимедиа", "price": 78000,
     "cpu": "AMD Ryzen 5 5600", "gpu": "Radeon RX 6600",
     "ram_gb": 16, "ssd_gb": 1000, "power_w": 450, "scores": [6, 7, 5, 6, 7, 4]},

    {"id": 5, "name": "Игровой Full HD", "price": 95000,
     "cpu": "AMD Ryzen 5 5600", "gpu": "GeForce RTX 4060",
     "ram_gb": 16, "ssd_gb": 1000, "power_w": 500, "scores": [7, 6, 5, 6, 7, 4]},

    {"id": 6, "name": "Игровой Full HD+", "price": 125000,
     "cpu": "Intel Core i5-13400F", "gpu": "GeForce RTX 4060 Ti",
     "ram_gb": 32, "ssd_gb": 1000, "power_w": 550, "scores": [8, 5, 7, 6, 6, 6]},

    {"id": 7, "name": "Киберспорт 240 Гц", "price": 148000,
     "cpu": "AMD Ryzen 5 7600", "gpu": "GeForce RTX 4070",
     "ram_gb": 32, "ssd_gb": 1000, "power_w": 600, "scores": [8, 4, 7, 6, 6, 9]},

    {"id": 8, "name": "Игровой 2K", "price": 178000,
     "cpu": "AMD Ryzen 7 7700", "gpu": "GeForce RTX 4070 SUPER",
     "ram_gb": 32, "ssd_gb": 2000, "power_w": 650, "scores": [9, 3, 7, 8, 5, 9]},

    {"id": 9, "name": "Рабочая станция CAD", "price": 205000,
     "cpu": "Intel Core i7-14700", "gpu": "NVIDIA RTX A2000 12GB",
     "ram_gb": 64, "ssd_gb": 2000, "power_w": 700, "scores": [9, 2, 9, 8, 4, 6]},

    {"id": 10, "name": "Флагман 4K", "price": 285000,
     "cpu": "AMD Ryzen 7 7800X3D", "gpu": "GeForce RTX 4080 SUPER",
     "ram_gb": 32, "ssd_gb": 2000, "power_w": 850, "scores": [9, 1, 7, 8, 3, 9]},

    # ---------- дополнительные конфигурации ----------
    {"id": 11, "name": "Компактный медиа-ПК", "price": 52000,
     "cpu": "Intel Core i3-14100", "gpu": "Встроенная Intel UHD 730",
     "ram_gb": 16, "ssd_gb": 512, "power_w": 200, "scores": [3, 9, 5, 4, 9, 6]},

    {"id": 12, "name": "Тихий офис Pro", "price": 58000,
     "cpu": "AMD Ryzen 5 5600GT", "gpu": "Встроенная Radeon Vega 7",
     "ram_gb": 16, "ssd_gb": 1000, "power_w": 250, "scores": [4, 8, 5, 6, 9, 4]},

    {"id": 13, "name": "Игровой бюджет AMD", "price": 82000,
     "cpu": "AMD Ryzen 5 5500", "gpu": "Radeon RX 6650 XT",
     "ram_gb": 16, "ssd_gb": 512, "power_w": 480, "scores": [6, 7, 5, 4, 7, 4]},

    {"id": 14, "name": "Игровой eSports", "price": 88000,
     "cpu": "Intel Core i5-12400F", "gpu": "Radeon RX 7600",
     "ram_gb": 16, "ssd_gb": 512, "power_w": 500, "scores": [7, 7, 5, 4, 7, 5]},

    {"id": 15, "name": "Стриминг Full HD", "price": 112000,
     "cpu": "AMD Ryzen 7 5700X", "gpu": "GeForce RTX 4060 Ti",
     "ram_gb": 32, "ssd_gb": 1000, "power_w": 550, "scores": [8, 6, 7, 6, 6, 4]},

    {"id": 16, "name": "Универсал AM5", "price": 132000,
     "cpu": "AMD Ryzen 5 7600", "gpu": "GeForce RTX 4060",
     "ram_gb": 32, "ssd_gb": 1000, "power_w": 550, "scores": [7, 5, 7, 6, 6, 9]},

    {"id": 17, "name": "Дизайн и графика", "price": 138000,
     "cpu": "Intel Core i5-14600KF", "gpu": "GeForce RTX 4060 Ti 16GB",
     "ram_gb": 32, "ssd_gb": 2000, "power_w": 600, "scores": [8, 5, 7, 8, 6, 6]},

    {"id": 18, "name": "Игровой 2K Pro", "price": 165000,
     "cpu": "Intel Core i5-14600KF", "gpu": "GeForce RTX 4070 SUPER",
     "ram_gb": 32, "ssd_gb": 1000, "power_w": 650, "scores": [9, 4, 7, 6, 5, 6]},

    {"id": 19, "name": "Видеомонтаж 4K", "price": 235000,
     "cpu": "AMD Ryzen 9 7900", "gpu": "GeForce RTX 4070 Ti SUPER",
     "ram_gb": 64, "ssd_gb": 4000, "power_w": 750, "scores": [9, 2, 9, 9, 4, 9]},

    {"id": 20, "name": "Нейросети и рендер", "price": 340000,
     "cpu": "Intel Core i9-14900K", "gpu": "GeForce RTX 4090",
     "ram_gb": 64, "ssd_gb": 4000, "power_w": 1000, "scores": [9, 1, 9, 9, 2, 6]},
]