from django.core.cache import cache
from django.db import migrations

CANONICAL_SLUG = "cod-points"

COD_TITLE = "خرید سی‌پی کالاف دیوتی موبایل (COD Points)"[:150]
COD_SUBTITLE = (
    "شارژ مستقیم و سریع سی‌پی کالاف دیوتی موبایل (CP) در بسته‌های ۲۰۰ تا ۵٬۰۰۰ سی‌پی برای بتل‌پس، گردونه متیک و لجندری"
)[:150]
COD_DELIVERY_INFO = "شارژ مستقیم روی اکانت اکتیویژن (کمتر از ۱۵ دقیقه)"[:200]
COD_DESCRIPTION = (
    "سی‌پی کالاف دیوتی موبایل (Call of Duty: Mobile CP / COD Points) ارز رسمی و پریمیوم بازی شوتر محبوب "
    "Call of Duty: Mobile ساخته شرکت Activision است که برای شرکت در گردونه‌های شانس (Lucky Draw)، خرید گان‌ها و "
    "اپراتورهای متیک (Mythic) و لجندری (Legendary)، فعال‌سازی بتل‌پس سیزن و تهیه کارت‌های ارتقای متیک استفاده می‌شود. "
    "در فروشگاه تایتان، تمامی بسته‌های پرکاربرد ۲۰۰، ۱٬۱۰۰، ۲٬۴۰۰ و ۵٬۰۰۰ سی‌پی در همین صفحه یکپارچه شده‌اند تا "
    "بسته دلخواه خود را با پرداخت ریالی و شارژ مستقیم روی اکانت اکتیویژن تحویل بگیرید.\n\n"
    "## سی‌پی کالاف دیوتی موبایل (CP) چیست و چه کاربردهایی دارد؟\n"
    "سی‌پی تنها واحد پول پریمیوم در Call of Duty: Mobile است که امکان دسترسی به اسکین‌های دارای افکت کیل اختصاصی، "
    "بتل‌پس هر فصل (با بازگشت ۱۰۰٪ سی‌پی مصرفی در تایر ۵۰)، بتل‌پس‌های قدیمی بخش BP Vault، باندل‌ها و کریت‌های ویژه را فراهم می‌کند.\n\n"
    "## راهنمای انتخاب بسته مناسب سی‌پی کالاف (۲۰۰ تا ۵٬۰۰۰ CP)\n"
    "- بسته ۲۰۰ سی‌پی: اقتصادی‌ترین گزینه برای امتحان کردن ۳ تا ۴ اسپین اول گردونه شانس یا تکمیل کسری بتل‌پس ریجن هند (۲۲۰ CP)\n"
    "- بسته ۱٬۱۰۰ سی‌پی (۸۰۰ + ۳۰۰ CP جایزه): پرفروش‌ترین انتخاب برای فعال‌سازی کامل بتل‌پس در هر سه ریجن (هند ۲۲۰، ایران ۳۶۰ و اروپا ۵۶۰ CP) به همراه سی‌پی اضافه برای گردونه\n"
    "- بسته ۲٬۴۰۰ سی‌پی (۲٬۰۰۰ + ۴۰۰ CP جایزه): مناسب خرید بتل‌پس باندل پریمیوم، باز کردن چند سیزن در BP Vault و پیشروی در دورهای گردونه\n"
    "- بسته ۵٬۰۰۰ سی‌پی (۴٬۰۰۰ + ۱٬۰۰۰ CP جایزه): بالاترین بونوس سی‌پی برای فول کردن گردونه‌های لجندری و خرید کارت‌های Mythic Upgrade\n\n"
    "## نحوه شارژ و خرید سی‌پی کالاف دیوتی موبایل از تایتان\n"
    "کافی است از منوی «انتخاب گزینه» در بالای صفحه مقدار سی‌پی موردنظر خود را انتخاب کرده و سفارش را ثبت نمایید. "
    "شارژ سی‌پی با رسید رسمی استور و مستقیم روی اکانت Activision شما در کمتر از ۱۵ دقیقه انجام می‌شود و اکانت شما ۱۰۰٪ در برابر سی‌پی منفی یا بن شدن ایمن است."
)
COD_TAGS = [
    "شامل بسته‌های ۲۰۰ تا ۵٬۰۰۰ CP با بونوس",
    "شارژ مستقیم اکانت اکتیویژن با رسید رسمی",
    "تحویل فوری کمتر از ۱۵ دقیقه",
    "تضمین ۱۰۰٪ عدم بن و منفی شدن CP",
]
COD_KEYWORDS = [
    "خرید سی پی کالاف دیوتی موبایل",
    "سی پی کالاف",
    "سی پی کالاف دیوتی موبایل",
    "خرید سی پی کالاف",
    "خرید سی پی ارزان",
    "قیمت سی پی کالاف دیوتی موبایل",
    "شارژ سی پی کالاف فوری",
    "COD Points",
    "CP Call of Duty Mobile",
    "خرید بتل پس کالاف دیوتی موبایل",
    "سی پی گردونه متیک کالاف",
    "خرید 200 سی پی کالاف",
    "خرید 1100 سی پی کالاف",
    "خرید 2400 سی پی کالاف",
    "خرید 5000 سی پی کالاف",
    "سی پی کالاف ریجن ایران",
    "سی پی کالاف ریجن هند",
    "شارژ اکانت اکتیویژن",
]
COD_META_TITLE = "خرید سی‌پی کالاف دیوتی موبایل (CP) ارزان با تحویل فوری | تایتان"[:70]
COD_META_DESCRIPTION = (
    "خرید سی‌پی کالاف دیوتی موبایل (COD Points) در بسته‌های ۲۰۰ تا ۵۰۰۰ CP با قیمت روز، پرداخت ریالی و شارژ مستقیم زیر ۱۵ دقیقه روی اکانت اکتیویژن در تایتان."
)[:160]
COD_IMAGE_ALT = "خرید سی‌پی کالاف دیوتی موبایل (COD Points / CP) با تحویل سریع از فروشگاه تایتان"[:150]

COD_GAME_TITLE = "کالاف دیوتی موبایل"[:80]
COD_GAME_META_TITLE = "خرید سی‌پی و محصولات کالاف دیوتی موبایل (Call of Duty) | تایتان"[:70]
COD_GAME_META_DESCRIPTION = (
    "فروشگاه تخصصی کالاف دیوتی موبایل در تایتان؛ خرید فوری سی‌پی (CP)، بتل‌پس و آیتم‌های Call of Duty Mobile با پرداخت ریالی، بدون خطر بن و پشتیبانی ۲۴ ساعته."
)[:160]


def update_cod_points_seo(apps, schema_editor):
    Product = apps.get_model("catalog", "Product")
    Game = apps.get_model("catalog", "Game")

    game = Game.objects.filter(slug="call-of-duty").first()
    if game is not None:
        game.title = COD_GAME_TITLE
        game.meta_title = COD_GAME_META_TITLE
        game.meta_description = COD_GAME_META_DESCRIPTION
        if not game.intro_text:
            game.intro_text = (
                "خرید سریع و مطمئن سی‌پی کالاف دیوتی موبایل (COD Points)، فعال‌سازی بتل‌پس و آیتم‌های ویژه "
                "Call of Duty: Mobile روی اکانت اکتیویژن با پرداخت ریالی و تحویل زیر ۱۵ دقیقه در تایتان."
            )
        game.save(
            update_fields=[
                "title",
                "meta_title",
                "meta_description",
                "intro_text",
                "updated_at",
            ]
        )

    product = Product.objects.filter(slug=CANONICAL_SLUG).first()
    if product is not None:
        specs = dict(product.specs or {})
        specs["region"] = "گلوبال — تمام ریجن‌ها (ایران ۳۶۰ · هند ۲۲۰ · اروپا/آمریکا ۵۶۰)"
        specs["delivery"] = "کمتر از ۱۵ دقیقه"
        specs["activation"] = "شارژ مستقیم و رسمی روی اکانت Activision"
        specs["keywords"] = "، ".join(COD_KEYWORDS)

        product.title = COD_TITLE
        product.subtitle = COD_SUBTITLE
        product.vendor = product.vendor or "Activision"
        product.delivery_type = "account"
        product.delivery_info = COD_DELIVERY_INFO
        product.description = COD_DESCRIPTION
        product.tags = COD_TAGS
        product.specs = specs
        product.meta_title = COD_META_TITLE
        product.meta_description = COD_META_DESCRIPTION
        product.image_alt = COD_IMAGE_ALT
        product.noindex = False
        if (
            product.original_price is not None
            and product.price is not None
            and product.original_price < product.price
        ):
            product.original_price = None
        product.save()

    cache.delete_many(["seo-sitemap-v1"])


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0007_consolidate_valorant_points"),
    ]

    operations = [
        migrations.RunPython(update_cod_points_seo, migrations.RunPython.noop),
    ]
