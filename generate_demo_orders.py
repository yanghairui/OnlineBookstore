
import random
import secrets
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.utils import timezone
from django.db import transaction
from django.contrib.auth import get_user_model

from bookstore.models import Book, Order, OrderItem


def generate_demo_orders():
    # 防止重复生成
    if Order.objects.filter(order_no__startswith='SIM').exists():
        print('检测到已有模拟订单，本次停止，避免重复生成。')
        return

    User = get_user_model()

    users = list(User.objects.filter(is_staff=False))
    books = list(Book.objects.filter(stock__gt=0))

    if not users:
        print('没有普通用户，无法生成模拟订单。')
        return

    if not books:
        print('没有可用图书，无法生成模拟订单。')
        return

    order_no_length = Order._meta.get_field('order_no').max_length
    tracking_length = Order._meta.get_field('tracking_number').max_length

    created_count = 0
    item_count = 0
    total_sales = Decimal('0.00')

    with transaction.atomic():

        today = timezone.localdate()

        for day_offset in range(29, -1, -1):

            order_date = today - timedelta(days=day_offset)

            # 每天随机生成1～4笔订单
            daily_orders = random.choices(
                [1, 2, 3, 4],
                weights=[1, 3, 4, 2]
            )[0]

            # 周末订单略多
            if order_date.weekday() >= 5:
                daily_orders = min(daily_orders + 1, 4)

            for _ in range(daily_orders):

                completed_at = timezone.make_aware(
                    datetime.combine(
                        order_date,
                        time(
                            random.randint(9, 21),
                            random.randint(0, 59)
                        )
                    )
                )

                created_at = completed_at - timedelta(
                    days=random.randint(1, 3),
                    hours=random.randint(1, 12)
                )

                paid_at = created_at + timedelta(minutes=5)
                shipped_at = created_at + timedelta(days=1)

                user = random.choice(users)

                order_no = (
                    'SIM' +
                    secrets.token_hex(order_no_length)[:order_no_length - 3]
                )

                tracking_number = (
                    'SIM' +
                    secrets.token_hex(tracking_length)[:tracking_length - 3]
                )

                order = Order.objects.create(
                    order_no=order_no,
                    checkout_token=None,
                    user=user,
                    receiver_name=user.username + '（模拟）',
                    phone='13900000000',
                    address='模拟收货地址（测试数据）',
                    total_amount=Decimal('0.00'),
                    status=Order.STATUS_COMPLETED,
                    payment_status=Order.PAYMENT_PAID,
                    paid_at=paid_at,
                    shipping_company='模拟物流',
                    tracking_number=tracking_number,
                    shipped_at=shipped_at,
                    completed_at=completed_at,
                )

                Order.objects.filter(pk=order.pk).update(
                    created_at=created_at,
                    updated_at=completed_at
                )

                # 随机选择1～3种图书
                selected_books = random.sample(
                    books,
                    min(random.randint(1, 3), len(books))
                )

                order_total = Decimal('0.00')

                for book in selected_books:

                    quantity = random.randint(1, 2)
                    price = book.price
                    subtotal = price * quantity

                    OrderItem.objects.create(
                        order=order,
                        book=book,
                        book_title=book.title,
                        book_author=book.author or '',
                        book_isbn=book.isbn,
                        unit_price=price,
                        quantity=quantity,
                        subtotal=subtotal,
                    )

                    order_total += subtotal
                    item_count += 1

                Order.objects.filter(pk=order.pk).update(
                    total_amount=order_total
                )

                created_count += 1
                total_sales += order_total

    print('\n========== 模拟订单生成完成 ==========')
    print('新增订单数量：', created_count)
    print('新增订单明细：', item_count)
    print('模拟销售总额：', total_sales)
    print('原有订单未修改')
    print('图书库存未修改')


generate_demo_orders()
