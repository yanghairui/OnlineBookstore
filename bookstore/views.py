from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q, Avg, Count
from django.db import transaction, IntegrityError
import uuid
from django.utils import timezone
from decimal import Decimal
from .models import (
    Book, UserProfile, Order, OrderItem, Cart, CartItem, BookReview, UserNotification
)
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.paginator import Paginator

def invalidate_checkout_token(user_cart):
    """
    购物车内容发生变化时，使之前的结算令牌失效。
    """
    if user_cart.checkout_token is not None:
        user_cart.checkout_token = None
        user_cart.save(update_fields=['checkout_token', 'updated_at'])

def get_user_cart(request):
    """
    获取当前用户的数据库购物车。
    同时把旧 Session 购物车中的商品合并进数据库。
    """
    user_cart, created = Cart.objects.get_or_create(user=request.user)

    session_cart = request.session.get('cart', {})
    cart_changed = False

    if session_cart:
        for book_id, quantity in session_cart.items():
            try:
                book = Book.objects.get(id=int(book_id))
                quantity = int(quantity)

                if quantity < 1 or book.stock < 1:
                    continue

                item, item_created = CartItem.objects.get_or_create(
                    cart=user_cart,
                    book=book,
                    defaults={'quantity': min(quantity, book.stock)}
                )

                if item_created:
                    cart_changed = True
                else:
                    new_quantity = min(
                        item.quantity + quantity,
                        book.stock
                    )

                    if new_quantity != item.quantity:
                        item.quantity = new_quantity
                        item.save(update_fields=['quantity', 'updated_at'])
                        cart_changed = True

            except (Book.DoesNotExist, ValueError, TypeError):
                continue

        request.session.pop('cart', None)
        request.session.modified = True

    if cart_changed:
        invalidate_checkout_token(user_cart)

    return user_cart

def get_cart_count(request):
    if not request.user.is_authenticated:
        return 0

    user_cart = get_user_cart(request)
    return sum(user_cart.items.values_list('quantity', flat=True))


def home(request):
    keyword = request.GET.get('q', '').strip()

    books = Book.objects.all()

    if keyword:
        books = books.filter(
            Q(title__icontains=keyword) |
            Q(author__icontains=keyword) |
            Q(category__icontains=keyword)
        )

    paginator = Paginator(books, 8)
    page_obj = paginator.get_page(request.GET.get('page'))

    cart_count = get_cart_count(request)

    context = {
        'books': page_obj.object_list,
        'page_obj': page_obj,
        'keyword': keyword,
        'cart_count': cart_count,
    }

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return render(
            request,
            'bookstore/_book_results.html',
            context
        )

    return render(request, 'bookstore/home.html', context)


def book_detail(request, book_id):
    book = get_object_or_404(Book, id=book_id)

    cart_count = get_cart_count(request)

    # 所有读者的评价，按发表时间从新到旧显示
    reviews = BookReview.objects.filter(
        book=book
    ).select_related('user').order_by('-created_at')

    rating_stats = reviews.aggregate(
        average_rating=Avg('rating'),
        review_count=Count('id')
    )

    eligible_order_items = OrderItem.objects.none()

    if request.user.is_authenticated:
        review_item_id = request.GET.get('review_item_id')

        if review_item_id:
            # 从订单详情进入：只查询指定的购买记录
            eligible_order_items = OrderItem.objects.filter(
                id=review_item_id,
                book=book,
                order__user=request.user,
                order__status=Order.STATUS_COMPLETED,
                order__payment_status=Order.PAYMENT_PAID
            ).exclude(
                id__in=BookReview.objects.filter(
                    user=request.user
                ).values_list('order_item_id', flat=True)
            )
        else:
            # 普通访问图书详情：不自动显示所有待评价表单
            eligible_order_items = OrderItem.objects.none()

    context = {
        'book': book,
        'cart_count': cart_count,
        'reviews': reviews,
        'average_rating': rating_stats['average_rating'],
        'review_count': rating_stats['review_count'],
        'eligible_order_items': eligible_order_items,
    }

    return render(request, 'bookstore/book_detail.html', context)

@login_required(login_url='login')
def checkout(request):
    user_cart = get_user_cart(request)

    db_items = user_cart.items.select_related('book').all()

    if not db_items.exists():
        messages.warning(request, '购物车是空的，请先挑选图书。')
        return redirect('home')

    cart_items = []
    total_price = Decimal('0.00')
    cart_count = 0

    for item in db_items:
        book = item.book
        quantity = item.quantity

        if quantity > book.stock:
            messages.error(
                request,
                f'《{book.title}》库存不足，请返回购物车修改数量。'
            )
            return redirect('cart')

        subtotal = book.price * quantity
        total_price += subtotal
        cart_count += quantity

        cart_items.append({
            'book': book,
            'quantity': quantity,
            'subtotal': subtotal,
        })

    if not cart_items:
        messages.warning(request, '购物车中的图书已不存在，请重新选购。')
        return redirect('cart')

    # 同一个购物车重复打开结算页面时，沿用原来的令牌
    if user_cart.checkout_token is None:
        user_cart.checkout_token = uuid.uuid4()
        user_cart.save(update_fields=['checkout_token', 'updated_at'])

    user_profile, created = UserProfile.objects.get_or_create(
        user=request.user
    )

    context = {
        'cart_items': cart_items,
        'total_price': total_price,
        'receiver_name': request.user.username,
        'phone': user_profile.phone,
        'address': user_profile.address,
        'cart_count': cart_count,
        'checkout_token': user_cart.checkout_token,
    }

    return render(request, 'bookstore/checkout.html', context)

@login_required(login_url='login')
def place_order(request):
    if request.method != 'POST':
        return redirect('checkout')

    receiver_name = request.POST.get('receiver_name', '').strip()
    phone = request.POST.get('phone', '').strip()
    address = request.POST.get('address', '').strip()

    if not receiver_name or not phone or not address:
        messages.error(request, '请完整填写收货人、联系电话和收货地址。')
        return redirect('checkout')

    if len(receiver_name) > 100 or len(phone) > 20:
        messages.error(request, '收货人或联系电话长度超出限制。')
        return redirect('checkout')

    # 读取并验证结算令牌
    token_string = request.POST.get('checkout_token', '').strip()

    try:
        checkout_token = uuid.UUID(token_string)
    except (ValueError, TypeError, AttributeError):
        messages.error(request, '结算页面无效，请重新进入结算页面。')
        return redirect('checkout')

    user_cart = get_user_cart(request)

    # 如果这个令牌已经创建过订单，直接返回原订单
    existing_order = Order.objects.filter(
        user=request.user,
        checkout_token=checkout_token
    ).first()

    if existing_order:
        messages.info(request, '该订单已经提交过，无需重复提交。')
        return redirect('payment', order_id=existing_order.id)

    # 防止使用购物车内容变化之前的旧结算页面提交
    if user_cart.checkout_token != checkout_token:
        messages.error(request, '结算页面已过期，请重新进入结算页面。')
        return redirect('checkout')

    order = None

    try:
        with transaction.atomic():
            # 事务内再次检查，防止重复请求先后进入
            existing_order = Order.objects.filter(
                user=request.user,
                checkout_token=checkout_token
            ).first()

            if existing_order:
                order = existing_order
            else:
                cart_items_db = list(
                    user_cart.items.select_for_update().select_related('book')
                )

                if not cart_items_db:
                    raise ValueError('购物车是空的，无法提交订单。')

                order_books = []
                total_amount = Decimal('0.00')

                # 先检查所有图书和库存
                for cart_item in cart_items_db:
                    quantity = cart_item.quantity

                    if quantity < 1:
                        raise ValueError('购物车商品数量无效。')

                    book = Book.objects.select_for_update().get(
                        id=cart_item.book_id
                    )

                    if book.stock < quantity:
                        raise ValueError(
                            f'《{book.title}》库存不足，当前仅剩 {book.stock} 本。'
                        )

                    subtotal = book.price * quantity
                    total_amount += subtotal

                    order_books.append({
                        'book': book,
                        'quantity': quantity,
                        'subtotal': subtotal,
                    })

                if not order_books:
                    raise ValueError('购物车中没有有效的图书。')

                # 创建订单，并保存本次结算令牌
                order = Order.objects.create(
                    user=request.user,
                    checkout_token=checkout_token,
                    receiver_name=receiver_name,
                    phone=phone,
                    address=address,
                    total_amount=total_amount,
                    status=Order.STATUS_PENDING,
                    payment_status=Order.PAYMENT_UNPAID,
                )

                # 创建订单明细并扣减库存
                for item in order_books:
                    book = item['book']
                    quantity = item['quantity']

                    OrderItem.objects.create(
                        order=order,
                        book=book,
                        book_title=book.title,
                        book_author=book.author,
                        book_isbn=book.isbn,
                        unit_price=book.price,
                        quantity=quantity,
                        subtotal=item['subtotal'],
                    )

                    book.stock -= quantity
                    book.save(update_fields=['stock'])

                # 订单创建成功后清空购物车
                user_cart.items.all().delete()

        if existing_order:
            messages.info(request, '该订单已经提交过，无需重复提交。')
        else:
            messages.success(request, '订单已创建，请完成模拟支付。')

        return redirect('payment', order_id=order.id)

    except IntegrityError:
        # 唯一约束作为最后一道防线
        # 必须在 atomic 事务退出后再查询
        existing_order = Order.objects.filter(
            user=request.user,
            checkout_token=checkout_token
        ).first()

        if existing_order:
            messages.info(request, '该订单已经提交过，无需重复提交。')
            return redirect('payment', order_id=existing_order.id)

        messages.error(request, '订单提交遇到冲突，请重新进入结算页面。')
        return redirect('checkout')

    except Book.DoesNotExist:
        messages.error(request, '购物车中的某本图书已不存在，请重新确认。')
        return redirect('cart')

    except (ValueError, TypeError) as exc:
        messages.error(request, f'订单提交失败：{exc}')
        return redirect('cart')

@login_required(login_url='login')
def payment(request, order_id):
    """
    模拟支付页面。
    只能支付当前登录用户自己的订单。
    """
    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    if order.status == Order.STATUS_CANCELLED:
        messages.error(request, '该订单已取消，不能继续支付。')
        return redirect('order_detail', order_id=order.id)

    if order.payment_status == Order.PAYMENT_PAID:
        messages.info(request, '该订单已经支付成功，无需重复支付。')
        return redirect('order_detail', order_id=order.id)

    return render(request, 'bookstore/payment.html', {
        'order': order,
    })


@login_required(login_url='login')
def process_payment(request, order_id):
    """
    处理模拟支付结果：
    success：模拟支付成功
    failed：模拟支付失败
    cancel：取消本次支付，订单仍保留
    """
    if request.method != 'POST':
        return redirect('order_detail', order_id=order_id)

    result = request.POST.get('result', '').strip()

    if result not in ('success', 'failed', 'cancel'):
        messages.error(request, '无效的支付操作。')
        return redirect('order_detail', order_id=order_id)

    with transaction.atomic():
        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id,
            user=request.user
        )

        if order.status == Order.STATUS_CANCELLED:
            messages.error(request, '该订单已取消，不能继续支付。')
            return redirect('order_detail', order_id=order.id)

        if order.payment_status == Order.PAYMENT_PAID:
            messages.info(request, '该订单已经支付成功，无需重复支付。')
            return redirect('order_detail', order_id=order.id)

        if result == 'cancel':
            messages.info(request, '已取消本次支付，订单仍为待支付状态。')
            return redirect('order_detail', order_id=order.id)

        if result == 'success':
            order.payment_status = Order.PAYMENT_PAID
            order.paid_at = timezone.now()
            order.save(update_fields=[
                'payment_status',
                'paid_at',
                'updated_at',
            ])

        elif result == 'failed':
            order.payment_status = Order.PAYMENT_FAILED
            order.paid_at = None
            order.save(update_fields=[
                'payment_status',
                'paid_at',
                'updated_at',
            ])

    if result == 'success':
        messages.success(request, '模拟支付成功！感谢您的购买。')
    else:
        messages.error(request, '模拟支付失败，请检查后重试。')

    return redirect('order_detail', order_id=order_id)


@login_required(login_url='login')
def add_to_cart(request, book_id):
    if request.method != 'POST':
        return redirect('book_detail', book_id=book_id)

    book = get_object_or_404(Book, id=book_id)

    if book.stock <= 0:
        return redirect('book_detail', book_id=book_id)

    user_cart = get_user_cart(request)

    item, created = CartItem.objects.get_or_create(
        cart=user_cart,
        book=book,
        defaults={'quantity': 1}
    )

    cart_changed = created

    if not created:
        if item.quantity < book.stock:
            item.quantity += 1
            item.save(update_fields=['quantity', 'updated_at'])
            cart_changed = True

    if cart_changed:
        invalidate_checkout_token(user_cart)

    return redirect('cart')

@login_required(login_url='login')
def cart(request):
    user_cart = get_user_cart(request)

    db_items = user_cart.items.select_related('book').all()

    cart_items = []
    total_price = Decimal('0.00')
    cart_count = 0

    for item in db_items:
        subtotal = item.book.price * item.quantity
        total_price += subtotal
        cart_count += item.quantity

        cart_items.append({
            'book': item.book,
            'quantity': item.quantity,
            'subtotal': subtotal,
        })

    context = {
        'cart_items': cart_items,
        'total_price': total_price,
        'cart_count': cart_count,
    }

    return render(request, 'bookstore/cart.html', context)

@login_required(login_url='login')
def remove_from_cart(request, book_id):
    if request.method != 'POST':
        return redirect('cart')

    user_cart = get_user_cart(request)

    deleted_count, details = CartItem.objects.filter(
        cart=user_cart,
        book_id=book_id
    ).delete()

    if deleted_count > 0:
        invalidate_checkout_token(user_cart)

    return redirect('cart')


@login_required(login_url='login')
def update_cart_quantity(request, book_id):
    if request.method != 'POST':
        return redirect('cart')

    user_cart = get_user_cart(request)

    item = CartItem.objects.filter(
        cart=user_cart,
        book_id=book_id
    ).select_related('book').first()

    if item is None:
        return redirect('cart')

    book = item.book
    current_quantity = item.quantity
    action = request.POST.get('action')
    cart_changed = False

    if action == 'increase':
        if current_quantity < book.stock:
            item.quantity += 1
            item.save(update_fields=['quantity', 'updated_at'])
            cart_changed = True
        else:
            messages.error(
                request,
                f'库存不足，当前库存仅剩 {book.stock} 本'
            )

    elif action == 'decrease':
        if current_quantity > 1:
            item.quantity -= 1
            item.save(update_fields=['quantity', 'updated_at'])
            cart_changed = True

    elif action == 'set':
        quantity_input = request.POST.get('quantity', '').strip()

        try:
            new_quantity = int(quantity_input)

            if new_quantity < 1:
                messages.error(request, '该宝贝至少购买 1 本')

            elif new_quantity > book.stock:
                messages.error(
                    request,
                    f'库存不足，当前库存仅剩 {book.stock} 本'
                )

            elif new_quantity != current_quantity:
                item.quantity = new_quantity
                item.save(update_fields=['quantity', 'updated_at'])
                cart_changed = True

        except (ValueError, TypeError):
            messages.error(request, '请输入有效的整数数量')

    if cart_changed:
        invalidate_checkout_token(user_cart)

    return redirect('cart')

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()

            login(request, user)
            get_user_cart(request)

            messages.success(request, '注册成功，欢迎来到拾光书屋！')

            return redirect('home')
    else:
        form = UserCreationForm()

    return render(request, 'bookstore/register.html', {
        'form': form,
    })


def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            get_user_cart(request)
            messages.success(request, f'欢迎回来，{user.username}！')
            return redirect('home')
    else:
        form = AuthenticationForm()

    return render(request, 'bookstore/login.html', {
        'form': form,
    })


def user_logout(request):
    if request.method == 'POST':
        logout(request)
        messages.success(request, '您已成功退出登录。')

    return redirect('home')


@login_required
def profile(request):
    from django.core.validators import validate_email
    from django.core.exceptions import ValidationError

    user_profile, created = UserProfile.objects.get_or_create(
        user=request.user
    )

    email_value = request.user.email
    phone_value = user_profile.phone
    address_value = user_profile.address
    error_message = ""

    if request.method == "POST":
        email_value = request.POST.get("email", "").strip()
        phone_value = request.POST.get("phone", "").strip()
        address_value = request.POST.get("address", "").strip()

        if len(phone_value) > 20:
            error_message = "手机号长度不能超过 20 个字符。"
        elif email_value:
            try:
                validate_email(email_value)
            except ValidationError:
                error_message = "邮箱格式不正确，请检查后重新输入。"

        if not error_message:
            request.user.email = email_value
            request.user.save(update_fields=["email"])

            user_profile.phone = phone_value
            user_profile.address = address_value
            user_profile.save()

            messages.success(
                request,
                "个人资料已成功保存。"
            )
            return redirect("profile")

    return render(request, 'bookstore/profile.html', {
        'user_profile': user_profile,
        'registered_at': request.user.date_joined,
        'email_value': email_value,
        'phone_value': phone_value,
        'address_value': address_value,
        'error_message': error_message,
    })


@login_required(login_url='login')
def my_orders(request):
    search_query = request.GET.get('q', '').strip()
    period = request.GET.get('period', 'all')
    status = request.GET.get('status', 'all')

    orders_list = Order.objects.filter(
        user=request.user
    ).prefetch_related('items').order_by('-created_at')

    if search_query:
        orders_list = orders_list.filter(
            order_no__icontains=search_query
        )

    if period in ('7', '30', '90'):
        from datetime import timedelta

        start_time = timezone.now() - timedelta(days=int(period))
        orders_list = orders_list.filter(
            created_at__gte=start_time
        )

    valid_statuses = [
        Order.STATUS_PENDING,
        Order.STATUS_SHIPPED,
        Order.STATUS_COMPLETED,
        Order.STATUS_CANCELLED,
    ]

    if status in valid_statuses:
        orders_list = orders_list.filter(status=status)
    else:
        status = 'all'

    paginator = Paginator(orders_list, 10)

    page_number = request.GET.get('page')
    orders = paginator.get_page(page_number)

    all_orders = Order.objects.filter(user=request.user)

    order_counts = {
        'all': all_orders.count(),
        'pending': all_orders.filter(
            status=Order.STATUS_PENDING
        ).count(),
        'shipped': all_orders.filter(
            status=Order.STATUS_SHIPPED
        ).count(),
        'completed': all_orders.filter(
            status=Order.STATUS_COMPLETED
        ).count(),
        'cancelled': all_orders.filter(
            status=Order.STATUS_CANCELLED
        ).count(),
    }

    return render(request, 'bookstore/my_orders.html', {
        'orders': orders,
        'search_query': search_query,
        'period': period,
        'status': status,
        'order_counts': order_counts,
    })



@login_required(login_url='login')
def order_detail(request, order_id):
    order = get_object_or_404(
        Order.objects.prefetch_related('items'),
        id=order_id,
        user=request.user
    )

    order_items = list(order.items.all())

    for item in order_items:
        item.review = BookReview.objects.filter(
            user=request.user,
            order_item_id=item.id
        ).first()

    return render(request, 'bookstore/order_detail.html', {
        'order': order,
        'order_items': order_items,
    })

@login_required(login_url='login')
def notification_list(request):
    notifications = UserNotification.objects.filter(
        user=request.user
    ).select_related('order')

    unread_count = notifications.filter(is_read=False).count()

    return render(request, 'bookstore/notifications.html', {
        'notifications': notifications,
        'unread_count': unread_count,
    })



@login_required(login_url='login')
def open_notification(request, notification_id):
    notification = get_object_or_404(
        UserNotification,
        id=notification_id,
        user=request.user
    )

    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=['is_read'])

    # 已发货通知：跳转到我的订单，并筛选已发货订单
    if notification.notification_type == UserNotification.TYPE_ORDER_SHIPPED:
        # 清除之前遗留的 Django 临时提示消息
        list(messages.get_messages(request))

        return redirect('/my-orders/?status=shipped')

    # 其他通知：保留原来的订单详情跳转
    return redirect(
        'order_detail',
        order_id=notification.order_id
    )


@login_required(login_url='login')
def cancel_order(request, order_id):
    if request.method != 'POST':
        return redirect('order_detail', order_id=order_id)

    try:
        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update(),
                id=order_id,
                user=request.user
            )

            # 只允许取消待处理且尚未支付的订单
            if (
                order.status != Order.STATUS_PENDING
                or order.payment_status == Order.PAYMENT_PAID
            ):
                messages.error(
                    request,
                    '当前订单状态不允许取消。已支付订单暂不支持直接取消。'
                )
                return redirect('order_detail', order_id=order.id)

            # 恢复订单商品库存
            for item in order.items.all():
                if item.book_id:
                    book = Book.objects.get(id=item.book_id)
                    book.stock += item.quantity
                    book.save(update_fields=['stock'])

            order.status = Order.STATUS_CANCELLED
            order.save(update_fields=['status', 'updated_at'])

        messages.success(request, '订单已成功取消，商品库存已恢复。')

    except Book.DoesNotExist:
        messages.error(request, '订单关联的图书不存在，取消操作失败。')

    return redirect('order_detail', order_id=order_id)



@login_required(login_url='login')
def confirm_receipt(request, order_id):
    if request.method != 'POST':
        return redirect(f"{reverse('my_orders')}?status=shipped")

    with transaction.atomic():
        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id,
            user=request.user
        )

        if order.status == Order.STATUS_COMPLETED:
            messages.info(request, '该订单已经确认收货，无需重复操作。')
            return redirect(f"{reverse('my_orders')}?status=shipped")

        if order.status != Order.STATUS_SHIPPED:
            messages.error(request, '只有已发货的订单才能确认收货。')
            return redirect(f"{reverse('my_orders')}?status=shipped")

        if order.payment_status != Order.PAYMENT_PAID:
            messages.error(request, '订单尚未支付，不能确认收货。')
            return redirect(f"{reverse('my_orders')}?status=shipped")

        order.status = Order.STATUS_COMPLETED
        order.completed_at = timezone.now()
        order.save(update_fields=[
            'status',
            'completed_at',
            'updated_at',
        ])

    messages.success(
        request,
        '确认收货成功！感谢您在拾光书屋购物，祝您阅读愉快！'
    )

    return redirect(f"{reverse('my_orders')}?status=shipped")


@login_required(login_url='login')
def submit_review(request, order_item_id):
    if request.method != 'POST':
        return redirect('home')

    order_item = get_object_or_404(
        OrderItem.objects.select_related('order', 'book'),
        id=order_item_id,
        order__user=request.user
    )

    book = order_item.book

    if not book:
        messages.error(request, '该订单商品已无法关联图书。')
        return redirect('home')

    if (
        order_item.order.status != Order.STATUS_COMPLETED
        or order_item.order.payment_status != Order.PAYMENT_PAID
    ):
        messages.error(request, '只有已支付且已完成的订单才能评价。')
        return redirect('book_detail', book_id=book.id)

    if BookReview.objects.filter(
        user=request.user,
        order_item=order_item
    ).exists():
        messages.warning(request, '这次购买记录已经评价过了。')
        return redirect('book_detail', book_id=book.id)

    try:
        rating = int(request.POST.get('rating', '0'))
    except (ValueError, TypeError):
        rating = 0

    content = request.POST.get('content', '').strip()

    if rating < 1 or rating > 5:
        messages.error(request, '请选择 1 到 5 星评分。')
        return redirect('book_detail', book_id=book.id)

    if not content:
        messages.error(request, '评价内容不能为空。')
        return redirect('book_detail', book_id=book.id)

    if len(content) > 2000:
        messages.error(request, '评价内容不能超过 2000 个字符。')
        return redirect('book_detail', book_id=book.id)

    try:
        with transaction.atomic():
            BookReview.objects.create(
                user=request.user,
                book=book,
                order_item=order_item,
                rating=rating,
                content=content
            )

        messages.success(request, '评价提交成功，感谢你的分享！')

    except IntegrityError:
        messages.warning(request, '这次购买记录已经评价过了。')

    return redirect('book_detail', book_id=book.id)

@login_required(login_url='login')
def edit_review(request, review_id):
    review = get_object_or_404(
        BookReview,
        id=review_id,
        user=request.user
    )

    if (
        review.order_item.order.status != Order.STATUS_COMPLETED
        or review.order_item.order.payment_status != Order.PAYMENT_PAID
    ):
        messages.error(request, '当前订单状态不允许修改评价。')
        return redirect('book_detail', book_id=review.book_id)

    if request.method == 'POST':
        try:
            rating = int(request.POST.get('rating', '0'))
        except (ValueError, TypeError):
            rating = 0

        content = request.POST.get('content', '').strip()

        if rating < 1 or rating > 5:
            messages.error(request, '请选择 1 到 5 星评分。')

        elif not content:
            messages.error(request, '评价内容不能为空。')

        elif len(content) > 2000:
            messages.error(request, '评价内容不能超过 2000 个字符。')

        else:
            review.rating = rating
            review.content = content
            review.save(update_fields=[
                'rating',
                'content',
                'updated_at',
            ])

            messages.success(request, '评价修改成功。')

    return redirect('book_detail', book_id=review.book_id)


@login_required(login_url='login')
def delete_review(request, review_id):
    if request.method != 'POST':
        return redirect('home')

    review = get_object_or_404(
        BookReview,
        id=review_id,
        user=request.user
    )

    book_id = review.book_id
    review.delete()

    messages.success(request, '评价已删除。')
    return redirect('book_detail', book_id=book_id)


@login_required(login_url='login')
def my_reviews(request):
    reviews = BookReview.objects.filter(
        user=request.user
    ).select_related(
        'book',
        'order_item',
        'order_item__order'
    ).order_by('-created_at')

    return render(request, 'bookstore/my_reviews.html', {
        'reviews': reviews,
    })