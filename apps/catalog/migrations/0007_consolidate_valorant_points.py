from decimal import ROUND_HALF_UP, Decimal

from django.core.cache import cache
from django.db import migrations, transaction
from django.db.models import Avg, Count

CANONICAL_SLUG = "valorant-points"

# (legacy_slug, option_label, fallback_price, fallback_original_price, sort_order)
LEGACY_VP_OPTIONS = [
    ("valorant-points-375", "۳۷۵ ولورانت پوینت (375 VP)", 180_000, 202_000, 1),
    ("valorant-point-825", "۸۲۵ ولورانت پوینت (825 VP)", 900_000, None, 2),
    ("valorant-points-1700", "۱٬۷۰۰ ولورانت پوینت (1700 VP)", 1_600_000, None, 3),
    ("valorant-point-2925", "۲٬۹۲۵ ولورانت پوینت (2925 VP)", 2_300_000, None, 4),
    ("valorant-point-4325", "۴٬۳۲۵ ولورانت پوینت (4325 VP)", 5_800_000, None, 5),
    ("valorant-point-8900", "۸٬۹۰۰ ولورانت پوینت (8900 VP)", 10_300_000, None, 6),
]

LEGACY_SLUGS = [slug for slug, *_ in LEGACY_VP_OPTIONS]

UNIFIED_TITLE = "خرید ولورانت پوینت (Valorant Points)"
UNIFIED_SUBTITLE = (
    "شارژ مستقیم و سریع ولورانت پوینت (VP) در بسته‌های ۳۷۵ تا ۸٬۹۰۰ پوینت برای بتل‌پس، اسکین و باندل"
)
UNIFIED_DELIVERY_INFO = "شارژ مستقیم روی اکانت رایوت گیمز (کمتر از ۱۵ دقیقه)"
UNIFIED_DESCRIPTION = (
    "ولورانت پوینت (Valorant Points یا به اختصار VP) ارز رسمی و اصلی بازی شوتر تاکتیکی Valorant ساخته شرکت Riot Games است "
    "که برای خرید اسکین‌های سلاح، چاقوهای کلکسیونی (Melee)، فعال‌سازی بتل‌پس فصل و پیشنهادهای ویژه Night Market استفاده می‌شود. "
    "در فروشگاه تایتان، تمامی بسته‌های ۳۷۵، ۸۲۵، ۱٬۷۰۰، ۲٬۹۲۵، ۴٬۳۲۵ و ۸٬۹۰۰ ولورانت پوینت در همین صفحه یکپارچه شده‌اند تا "
    "مقدار دلخواه خود را انتخاب کرده و با پرداخت ریالی، شارژ مستقیم و قانونی روی اکانت خود دریافت کنید.\n\n"
    "## ولورانت پوینت (VP) چیست و چه کاربردی دارد؟\n"
    "ولورانت پوینت تنها واحد پولی پریمیوم در بازی Valorant است که با آن می‌توانید اسکین‌های محبوب با انیمیشن و فینیشر اختصاصی "
    "(مانند مجموعه‌های Kuronami، Reaver، Prime، Prelude to Chaos و Champions)، بتل‌پس هر اکت (۱٬۰۰۰ VP)، ایجنت‌های جدید و رادیانیت پوینت را آزاد کنید.\n\n"
    "## راهنمای انتخاب بسته مناسب ولورانت پوینت\n"
    "- بسته ۳۷۵ و ۸۲۵ ولورانت پوینت: بهترین گزینه اقتصادی برای جبران کسری موجودی اکانت جهت خرید بتل‌پس یا اسکین‌های تخفیف‌خورده Night Market\n"
    "- بسته ۱٬۷۰۰ ولورانت پوینت: پرفروش‌ترین انتخاب برای فعال‌سازی کامل بتل‌پس فصل (۱٬۰۰۰ VP) به همراه ۷۰۰ پوینت ذخیره یا خرید اسکین‌های پریمیوم (۱٬۷۷۵ VP)\n"
    "- بسته ۲٬۹۲۵ ولورانت پوینت: مناسب خرید اسکین‌های رده Exclusive و Ultra (۲٬۱۷۵ تا ۲٬۴۷۵ VP) یا خرید هم‌زمان بتل‌پس و یک اسکین پریمیوم\n"
    "- بسته ۴٬۳۲۵ ولورانت پوینت: ایده‌آل برای تهیه چاقوها و کارامبیت‌های خاص (۳٬۵۵۰ تا ۴٬۳۵۰ VP) به همراه Bonus VP بیشتر\n"
    "- بسته ۸٬۹۰۰ ولورانت پوینت: کامل‌ترین و به‌صرفه‌ترین بسته برای خرید یک‌جای باندل کامل استور (۷٬۱۰۰ تا ۸٬۷۰۰ VP) همراه با نایف رایگان باندل\n\n"
    "## نحوه شارژ و خرید ولورانت پوینت از تایتان\n"
    "کافی است از منوی «انتخاب گزینه» در بالای صفحه مقدار VP موردنظر خود را انتخاب کرده و سفارش را ثبت نمایید. "
    "شارژ ولورانت پوینت به صورت ۱۰۰٪ قانونی و مستقیم روی اکانت Riot Games شما در کمتر از ۱۵ دقیقه انجام می‌شود و پشتیبانی ۲۴ ساعته تایتان در تمام مراحل همراه شماست."
)
UNIFIED_TAGS = [
    "شامل تمام بسته‌های ۳۷۵ تا ۸٬۹۰۰ VP",
    "شارژ مستقیم و قانونی اکانت Riot",
    "تحویل سریع کمتر از ۱۵ دقیقه",
    "مناسب بتل‌پس، نایت مارکت و باندل کامل",
]
UNIFIED_KEYWORDS = [
    "خرید ولورانت پوینت",
    "ولورانت پوینت",
    "پوینت ولورانت",
    "قیمت ولورانت پوینت",
    "خرید VP ولورانت",
    "Valorant Points",
    "خرید بتل پس ولورانت",
    "خرید 375 ولورانت پوینت",
    "خرید 825 ولورانت پوینت",
    "خرید 1700 ولورانت پوینت",
    "خرید 2925 ولورانت پوینت",
    "خرید 4325 ولورانت پوینت",
    "خرید 8900 ولورانت پوینت",
]
UNIFIED_META_TITLE = "خرید ولورانت پوینت (Valorant Points / VP) ارزان و فوری | تایتان"[:70]
UNIFIED_META_DESCRIPTION = (
    "خرید ولورانت پوینت (VP) در بسته‌های ۳۷۵ تا ۸۹۰۰ پوینت با پرداخت ریالی و شارژ مستقیم روی اکانت Riot Games برای بتل‌پس و اسکین در فروشگاه تایتان."
)[:160]
UNIFIED_IMAGE_ALT = "خرید ولورانت پوینت (Valorant Points / VP) از فروشگاه تایتان"[:150]


def consolidate_valorant_points(apps, schema_editor):
    Product = apps.get_model("catalog", "Product")
    ProductVariant = apps.get_model("catalog", "ProductVariant")
    ProductImage = apps.get_model("catalog", "ProductImage")
    Review = apps.get_model("catalog", "Review")
    WishlistItem = apps.get_model("catalog", "WishlistItem")
    CartItem = apps.get_model("orders", "CartItem")
    OrderItem = apps.get_model("orders", "OrderItem")
    Promo = apps.get_model("content", "Promo")
    Guide = apps.get_model("content", "Guide")
    Redirect = apps.get_model("core", "Redirect")

    target_path = f"/product/{CANONICAL_SLUG}"

    with transaction.atomic():
        # Always ensure 301 redirects from retired individual VP slugs to /product/valorant-points
        # and remove any reverse redirect originating from /product/valorant-points.
        Redirect.objects.filter(old_path=target_path).delete()
        for legacy_slug in LEGACY_SLUGS:
            legacy_path = f"/product/{legacy_slug}"
            Redirect.objects.filter(new_path=legacy_path).exclude(old_path=target_path).update(
                new_path=target_path
            )
            Redirect.objects.update_or_create(
                old_path=legacy_path,
                defaults={
                    "new_path": target_path,
                    "is_permanent": True,
                    "is_active": True,
                },
            )

        all_vp_slugs = [CANONICAL_SLUG, *LEGACY_SLUGS]
        existing_products = list(Product.objects.filter(slug__in=all_vp_slugs))
        if not existing_products:
            return

        by_slug = {p.slug: p for p in existing_products}

        # Snapshot pricing/stock of each tier from existing DB rows before merging.
        resolved_options = []
        for legacy_slug, label, fb_price, fb_orig, sort_order in LEGACY_VP_OPTIONS:
            src = by_slug.get(legacy_slug)
            if src and src.price:
                v_price = src.price
                v_orig = (
                    src.original_price
                    if (src.original_price and src.original_price >= src.price)
                    else None
                )
                v_stock = src.stock
            else:
                v_price = fb_price
                v_orig = fb_orig
                v_stock = None
            resolved_options.append((legacy_slug, label, v_price, v_orig, v_stock, sort_order))

        # Pick canonical row (prefer existing 'valorant-points', otherwise promote 'valorant-points-375' or first found).
        canonical = by_slug.get(CANONICAL_SLUG)
        if canonical is None:
            for slug in LEGACY_SLUGS:
                if slug in by_slug:
                    canonical = by_slug[slug]
                    break

        other_products = [p for p in existing_products if p.pk != canonical.pk]

        # Choose a clean cover image without a hardcoded "375" badge if available among the merged rows.
        preferred_image_slugs = [
            "valorant-point-2925",
            "valorant-points-1700",
            "valorant-point-825",
            "valorant-point-4325",
            "valorant-point-8900",
            CANONICAL_SLUG,
        ]
        chosen_image = None
        gallery_candidates = []
        for slug in preferred_image_slugs:
            prod = by_slug.get(slug)
            img_name = str(prod.image) if (prod and prod.image) else ""
            if img_name and "375" not in img_name:
                if chosen_image is None:
                    chosen_image = prod.image
                elif str(prod.image) != str(chosen_image):
                    gallery_candidates.append((prod.image, f"{UNIFIED_IMAGE_ALT} — نمای {len(gallery_candidates) + 2}"))

        # Merge platform M2M links across all VP rows.
        platform_ids = set(canonical.platforms.values_list("pk", flat=True))
        for other in other_products:
            platform_ids.update(other.platforms.values_list("pk", flat=True))

        specs = dict(canonical.specs or {})
        specs.setdefault("region", "ترکیه / گلوبال (مطابق ریجن اکانت Riot)")
        specs["delivery"] = "کمتر از ۱۵ دقیقه"
        specs["activation"] = "شارژ مستقیم روی اکانت Riot Games"
        specs["keywords"] = "، ".join(UNIFIED_KEYWORDS)

        max_popularity = max([canonical.popularity or 0, *[p.popularity or 0 for p in other_products], 115])

        canonical.slug = CANONICAL_SLUG
        canonical.title = UNIFIED_TITLE
        canonical.subtitle = UNIFIED_SUBTITLE
        canonical.vendor = canonical.vendor or "Riot Games"
        canonical.delivery_type = "account"
        canonical.delivery_info = UNIFIED_DELIVERY_INFO
        canonical.description = UNIFIED_DESCRIPTION
        canonical.tags = UNIFIED_TAGS
        canonical.specs = specs
        canonical.meta_title = UNIFIED_META_TITLE
        canonical.meta_description = UNIFIED_META_DESCRIPTION
        canonical.image_alt = UNIFIED_IMAGE_ALT
        canonical.noindex = False
        canonical.is_active = True
        canonical.is_bestseller = True
        canonical.popularity = max_popularity
        if chosen_image is not None:
            canonical.image = chosen_image
        # Reset original_price prior to save so check constraint holds regardless of previous price.
        if canonical.original_price is not None and canonical.price is not None and canonical.original_price < canonical.price:
            canonical.original_price = None
        canonical.save()

        if platform_ids:
            canonical.platforms.set(platform_ids)

        existing_gallery_paths = set(
            ProductImage.objects.filter(product_id=canonical.pk).values_list("image", flat=True)
        )
        next_sort = ProductImage.objects.filter(product_id=canonical.pk).count()
        for idx, (gal_img, gal_alt) in enumerate(gallery_candidates):
            if str(gal_img) not in existing_gallery_paths:
                ProductImage.objects.create(
                    product_id=canonical.pk,
                    image=gal_img,
                    alt=gal_alt[:150],
                    sort_order=next_sort + idx,
                )
                existing_gallery_paths.add(str(gal_img))

        # Upsert the 6 official VP options on canonical.
        variant_by_slug = {}
        official_labels = set()
        for legacy_slug, label, v_price, v_orig, v_stock, sort_order in resolved_options:
            official_labels.add(label)
            variant_obj, _ = ProductVariant.objects.update_or_create(
                product_id=canonical.pk,
                label=label,
                defaults={
                    "price": v_price,
                    "original_price": v_orig,
                    "stock": v_stock,
                    "sort_order": sort_order,
                },
            )
            variant_by_slug[legacy_slug] = variant_obj

        default_variant = variant_by_slug["valorant-points-375"]

        # Re-point any cart items referencing stale variants on canonical before removing stale variants.
        stale_variants = list(
            ProductVariant.objects.filter(product_id=canonical.pk).exclude(label__in=official_labels)
        )
        if stale_variants:
            stale_ids = [sv.pk for sv in stale_variants]
            for ci in CartItem.objects.filter(product_id=canonical.pk, variant_id__in=stale_ids):
                existing_line = CartItem.objects.filter(
                    cart_id=ci.cart_id,
                    product_id=canonical.pk,
                    variant_id=default_variant.pk,
                ).exclude(pk=ci.pk).first()
                if existing_line:
                    existing_line.quantity = min(20, existing_line.quantity + ci.quantity)
                    existing_line.save(update_fields=["quantity"])
                    ci.delete()
                else:
                    ci.variant_id = default_variant.pk
                    ci.save(update_fields=["variant"])
            ProductVariant.objects.filter(pk__in=stale_ids).delete()

        # Also ensure any variant-less cart line on canonical points to the default option.
        for ci in CartItem.objects.filter(product_id=canonical.pk, variant_id__isnull=True):
            existing_line = CartItem.objects.filter(
                cart_id=ci.cart_id,
                product_id=canonical.pk,
                variant_id=default_variant.pk,
            ).exclude(pk=ci.pk).first()
            if existing_line:
                existing_line.quantity = min(20, existing_line.quantity + ci.quantity)
                existing_line.save(update_fields=["quantity"])
                ci.delete()
            else:
                ci.variant_id = default_variant.pk
                ci.save(update_fields=["variant"])

        # Re-point all FKs/M2Ms from retired VP products onto canonical + matching variant.
        for other in other_products:
            mapped_variant = variant_by_slug.get(other.slug, default_variant)

            # 1. OrderItems
            for oi in OrderItem.objects.filter(product_id=other.pk):
                oi.product_id = canonical.pk
                if oi.variant_id is None:
                    oi.variant_id = mapped_variant.pk
                if not oi.variant_label:
                    oi.variant_label = mapped_variant.label
                oi.save(update_fields=["product", "variant", "variant_label"])

            # 2. CartItems
            for ci in CartItem.objects.filter(product_id=other.pk):
                existing_line = CartItem.objects.filter(
                    cart_id=ci.cart_id,
                    product_id=canonical.pk,
                    variant_id=mapped_variant.pk,
                ).first()
                if existing_line:
                    existing_line.quantity = min(20, existing_line.quantity + ci.quantity)
                    existing_line.save(update_fields=["quantity"])
                    ci.delete()
                else:
                    ci.product_id = canonical.pk
                    ci.variant_id = mapped_variant.pk
                    ci.save(update_fields=["product", "variant"])

            # 3. WishlistItems
            for wi in WishlistItem.objects.filter(product_id=other.pk):
                if WishlistItem.objects.filter(user_id=wi.user_id, product_id=canonical.pk).exists():
                    wi.delete()
                else:
                    wi.product_id = canonical.pk
                    wi.save(update_fields=["product"])

            # 4. Reviews
            for rev in Review.objects.filter(product_id=other.pk):
                if Review.objects.filter(user_id=rev.user_id, product_id=canonical.pk).exists():
                    rev.delete()
                else:
                    rev.product_id = canonical.pk
                    rev.save(update_fields=["product"])

            # 5. Promos
            Promo.objects.filter(product_id=other.pk).update(product_id=canonical.pk)

            # 6. Guides M2M
            for guide in Guide.objects.filter(products=other):
                guide.products.add(canonical)
                guide.products.remove(other)

        if other_products:
            Product.objects.filter(pk__in=[p.pk for p in other_products]).delete()

        # Update Promo links pointing to retired VP slugs.
        for legacy_slug in LEGACY_SLUGS:
            Promo.objects.filter(link=f"/product/{legacy_slug}").update(link=target_path)

        # Update Guide body links pointing to retired VP slugs.
        for guide in Guide.objects.filter(slug="valorant-points"):
            guide.products.add(canonical)
            updated_body = guide.body or ""
            old_sentence = (
                "بسته‌های [۳۷۵](/product/valorant-points-375)، [۸۲۵](/product/valorant-point-825)، "
                "[۱۷۰۰](/product/valorant-points-1700)، [۲۹۲۵](/product/valorant-point-2925)، "
                "[۴۳۲۵](/product/valorant-point-4325) و [۸۹۰۰](/product/valorant-point-8900) ولورانت پوینت در فروشگاه موجود است."
            )
            new_sentence = (
                "تمام بسته‌های ۳۷۵، ۸۲۵، ۱٬۷۰۰، ۲٬۹۲۵، ۴٬۳۲۵ و ۸٬۹۰۰ ولورانت پوینت در صفحه "
                "[خرید ولورانت پوینت](/product/valorant-points) یکپارچه شده‌اند و می‌توانید مقدار دلخواه را از منوی گزینه‌ها انتخاب کنید."
            )
            if old_sentence in updated_body:
                updated_body = updated_body.replace(old_sentence, new_sentence)
            for legacy_slug in LEGACY_SLUGS:
                updated_body = updated_body.replace(f"/product/{legacy_slug}", target_path)
            if updated_body != guide.body:
                guide.body = updated_body
                guide.save(update_fields=["body", "updated_at"])

        # Recalculate rating aggregates on canonical.
        stats = Review.objects.filter(product_id=canonical.pk, is_approved=True).aggregate(
            avg=Avg("rating"), count=Count("id")
        )
        avg_rating = Decimal(stats["avg"] or 0).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        # Refresh variant price/stock cache on canonical (matching catalog.services.sync_variant_summary).
        final_variants = list(
            ProductVariant.objects.filter(product_id=canonical.pk).order_by("price", "sort_order", "pk")
        )
        cheapest, priciest = final_variants[0], final_variants[-1]
        stocks = [v.stock for v in final_variants]
        Product.objects.filter(pk=canonical.pk).update(
            has_variants=True,
            price=cheapest.price,
            original_price=cheapest.original_price,
            price_max=priciest.price,
            stock=None if None in stocks else sum(stocks),
            rating_avg=avg_rating,
            review_count=stats["count"] or 0,
        )

    cache.delete_many(["seo-sitemap-v1", "seo-redirects-v1"])


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0006_product_seo_descriptions"),
        ("orders", "0002_alter_cart_options_alter_cartitem_options_and_more"),
        ("content", "0012_invite_team_guide"),
        ("core", "0002_initial"),
    ]

    operations = [
        migrations.RunPython(consolidate_valorant_points, migrations.RunPython.noop),
    ]
