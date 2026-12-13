import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from business.models import BusinessProfile
from business.utils import ensure_hours
from catalog.models import Category, Product
from journey.models import Customer, FollowUp, Inquiry
from marketing.generators import template_copy
from marketing.models import AdCopy, Campaign, LinkClick, TrackedLink
from orders.models import PAID_STATUSES, Order, OrderItem, Payment

DEMO_USER = "demo"
DEMO_PASSWORD = "secret~+removed"

CATEGORIES = ["Baskets", "Jewellery", "Home decor"]

PRODUCTS = [
    ("Handwoven Sisal Basket", "Baskets", 1800, 14, "Sturdy handwoven basket in natural sisal, ideal for storage or shopping."),
    ("Kiondo Shopping Bag", "Baskets", 2500, 9, "Classic kiondo with leather straps, woven by women artisans in Kericho."),
    ("Beaded Maasai Necklace", "Jewellery", 1200, 25, "Colourful beaded collar necklace, each piece made by hand."),
    ("Brass Bangle Set", "Jewellery", 950, 18, "Set of three polished brass bangles with a hammered finish."),
    ("Soapstone Candle Holder", "Home decor", 1400, 7, "Hand-carved soapstone holder that gives any table a warm glow."),
    ("Wall Hanging Mat", "Home decor", 3200, 4, "Woven wall mat in earth tones. Brings texture to your living room."),
    ("Ankara Cushion Cover", "Home decor", 700, 30, "Bright Ankara fabric cushion cover, 45 x 45 cm."),
    ("Beaded Key Holder", "Jewellery", 450, 0, "Practical beaded key ring in assorted colours."),
]

CUSTOMERS = [
    ("Wanjiru Kamau", "0712000111"),
    ("Brian Kiprop", "0723000222"),
    ("Achieng Otieno", "0734000333"),
    ("Kevin Mutai", "0745000444"),
    ("Faith Chebet", "0756000555"),
    ("Hassan Ali", "0111000666"),
    ("Mercy Wambui", "0722000777"),
    ("Joseph Langat", "0733000888"),
]

MESSAGES = [
    "Hi, is this still available? Can you deliver to Nakuru?",
    "How much for three pieces?",
    "Do you have it in other colours?",
    "I saw this on your page, can I come and see it tomorrow?",
    "Please share payment details.",
    "What is the delivery fee within Kericho?",
]


def phone254(local):
    return "254" + local[1:]


class Command(BaseCommand):
    help = "Create a demo user, business, products, campaigns, links, inquiries and orders."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete the existing demo data first.")

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        existing = User.objects.filter(username=DEMO_USER).first()
        if existing and not options["reset"]:
            self.stdout.write(self.style.WARNING("Demo data already exists. Use --reset to rebuild it."))
            return
        if existing:
            existing.delete()

        random.seed(7)
        now = timezone.now()
        user = User.objects.create_user(
            DEMO_USER, "demo@example.com", DEMO_PASSWORD, first_name="Demo"
        )
        business = BusinessProfile.objects.create(
            owner=user,
            name="Zawadi Crafts Kericho",
            tagline="Handmade gifts with a Kenyan heart",
            description="We sell handwoven baskets, beaded jewellery and home decor made by local artisans in Kericho. Order on WhatsApp, Instagram or right here.",
            phone="0712345678",
            whatsapp="0712345678",
            email="hello@zawadicrafts.example",
            address="Moi Road, next to the Kericho bus park",
            city="Kericho",
            latitude="-0.367700",
            longitude="35.283100",
            delivery_policy="Free pickup in Kericho town. Delivery countrywide within 2 to 4 days.",
            payment_policy="M-Pesa or cash on pickup.",
            return_policy="Returns accepted within 3 days if the item is unused.",
            instagram_url="https://instagram.com/zawadicrafts",
            tiktok_url="https://tiktok.com/@zawadicrafts",
            facebook_url="https://facebook.com/zawadicrafts",
            storefront_views=240,
        )
        ensure_hours(business)

        categories = {name: Category.objects.create(business=business, name=name) for name in CATEGORIES}
        products = []
        for name, cat, price, stock, desc in PRODUCTS:
            product = Product.objects.create(
                business=business,
                category=categories[cat],
                name=name,
                price=price,
                stock=stock,
                description=desc,
                views=random.randint(15, 90),
            )
            products.append(product)

        channels = ["instagram", "tiktok", "whatsapp", "facebook"]
        links = {}
        for index, channel in enumerate(channels):
            link = TrackedLink.objects.create(
                business=business,
                label=f"{channel.title()} bio link",
                channel=channel,
                product=products[index % len(products)] if index < 3 else None,
            )
            links[channel] = link

        campaigns = [
            Campaign.objects.create(
                business=business,
                name="Festive Gifting Week",
                description="Gift bundles for the festive season.",
                channel="instagram",
                start_at=now - timedelta(days=2),
                end_at=now + timedelta(days=5),
            ),
            Campaign.objects.create(
                business=business,
                name="New Year Home Refresh",
                description="Decor to start the year right.",
                channel="facebook",
                start_at=now + timedelta(days=10),
                end_at=now + timedelta(days=20),
            ),
            Campaign.objects.create(
                business=business,
                name="Black Friday Baskets",
                description="Discounts on baskets and kiondo bags.",
                channel="tiktok",
                start_at=now - timedelta(days=20),
                end_at=now - timedelta(days=14),
            ),
        ]
        campaigns[0].products.set(products[0:3])
        campaigns[1].products.set(products[4:7])
        campaigns[2].products.set(products[0:2])

        for channel, campaign in zip(["instagram", "facebook", "tiktok"], campaigns):
            TrackedLink.objects.create(
                business=business,
                label=f"{campaign.name} ({channel.title()})",
                channel=channel,
                campaign=campaign,
                product=campaign.products.first(),
            )

        for link in TrackedLink.objects.filter(business=business):
            total = random.randint(6, 40)
            LinkClick.objects.bulk_create(
                [
                    LinkClick(link=link, referrer=f"https://{link.channel}.com/", user_agent="Seeded demo")
                    for _ in range(total)
                ]
            )
            TrackedLink.objects.filter(pk=link.pk).update(clicks=total)

        for product, channel in zip(products[:4], channels):
            data = template_copy(product, business, channel, random.choice(["friendly", "urgent", "premium", "playful"]))
            AdCopy.objects.create(business=business, product=product, channel=channel, **data)

        customers = [
            Customer.objects.create(business=business, name=name, phone=phone254(phone))
            for name, phone in CUSTOMERS
        ]

        today = timezone.localdate()
        statuses = ["new", "new", "contacted", "contacted", "negotiating", "negotiating", "converted", "converted", "converted", "lost", "new", "contacted"]
        inquiries = []
        for index, status in enumerate(statuses):
            channel = channels[index % 4]
            follow_up = None
            if status in ("contacted", "negotiating"):
                follow_up = today + timedelta(days=random.choice([-3, -1, 1, 3]))
            inquiry = Inquiry.objects.create(
                business=business,
                customer=customers[index % len(customers)],
                product=products[index % len(products)],
                tracked_link=links[channel],
                source_channel=channel,
                message=random.choice(MESSAGES),
                status=status,
                follow_up_date=follow_up,
            )
            Inquiry.objects.filter(pk=inquiry.pk).update(
                created_at=now - timedelta(days=random.randint(0, 25), hours=random.randint(0, 12))
            )
            inquiries.append(inquiry)
            if status in ("contacted", "negotiating"):
                FollowUp.objects.create(inquiry=inquiry, note="Called the customer and shared prices.")

        converted = [i for i in inquiries if i.status == "converted"]

        def make_order(customer, items, status, days_ago, inquiry=None):
            order = Order.objects.create(
                business=business,
                customer=customer,
                inquiry=inquiry,
                status=status,
                delivery_address="Kericho town",
            )
            for product, quantity in items:
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    product_name=product.name,
                    unit_price=product.price,
                    quantity=quantity,
                )
            order.recalculate_total()
            Order.objects.filter(pk=order.pk).update(created_at=now - timedelta(days=days_ago))
            if status in PAID_STATUSES:
                Payment.objects.create(
                    order=order,
                    phone=customer.phone,
                    amount=order.total,
                    checkout_request_id=f"ws_CO_DEMO{order.pk}",
                    receipt_number=f"DEMO{order.pk:05d}",
                    status="success",
                    result_desc="Demo payment",
                )

        make_order(converted[0].customer, [(converted[0].product, 1)], "delivered", 22, converted[0])
        make_order(converted[1].customer, [(converted[1].product, 2)], "shipped", 9, converted[1])
        make_order(converted[2].customer, [(converted[2].product, 1)], "paid", 3, converted[2])
        make_order(customers[3], [(products[2], 2), (products[3], 1)], "delivered", 15)
        make_order(customers[4], [(products[6], 4)], "processing", 6)
        make_order(customers[5], [(products[0], 1), (products[4], 1)], "pending", 1)
        make_order(customers[6], [(products[1], 1)], "cancelled", 11)

        self.stdout.write(self.style.SUCCESS("Demo data created."))
        self.stdout.write(f"Log in at /accounts/login/ as '{DEMO_USER}' with password '{DEMO_PASSWORD}'.")
        self.stdout.write(f"Storefront: /store/{business.slug}/")
