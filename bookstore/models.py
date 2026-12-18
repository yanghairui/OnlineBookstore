
import uuid

from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class Book(models.Model):
    title = models.CharField(max_length=200, verbose_name="书名")
    author = models.CharField(max_length=100, verbose_name="作者")
    category = models.CharField(max_length=100, verbose_name="分类")
    isbn = models.CharField(max_length=20, unique=True, verbose_name="ISBN")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="价格")
    cover = models.URLField(max_length=500, blank=True, verbose_name="封面图片")
    stock = models.PositiveIntegerField(default=0, verbose_name="库存")
    description = models.TextField(blank=True, verbose_name="图书简介")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")

    class Meta:
        verbose_name = "图书"
        verbose_name_plural = "图书"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="用户"
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="手机号"
    )
    address = models.TextField(
        blank=True,
        verbose_name="收货地址"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="创建时间"
    )

    class Meta:
        verbose_name = "用户资料"
        verbose_name_plural = "用户资料"

    def __str__(self):
        return f"{self.user.username} 的个人资料"


class Cart(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cart",
        verbose_name="所属用户"
    )

    checkout_token = models.UUIDField(
        null=True,
        blank=True,
        verbose_name="当前结算令牌"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="创建时间"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="更新时间"
    )

    class Meta:
        verbose_name = "购物车"
        verbose_name_plural = "购物车"

    def __str__(self):
        return f"{self.user.username} 的购物车"


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="所属购物车"
    )
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="cart_items",
        verbose_name="图书"
    )
    quantity = models.PositiveIntegerField(
        default=1,
        verbose_name="购买数量"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="加入时间"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="更新时间"
    )

    class Meta:
        verbose_name = "购物车商品"
        verbose_name_plural = "购物车商品"
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "book"],
                name="unique_book_per_cart"
            )
        ]

    def __str__(self):
        return f"{self.book.title} x {self.quantity}"


class Order(models.Model):
    # 订单状态
    STATUS_PENDING = "pending"
    STATUS_SHIPPED = "shipped"
    STATUS_COMPLETED = "completed"
    STATUS_CANCELLED = "cancelled"

    STATUS_CHOICES = [
        (STATUS_PENDING, "待处理"),
        (STATUS_SHIPPED, "已发货"),
        (STATUS_COMPLETED, "已完成"),
        (STATUS_CANCELLED, "已取消"),
    ]

    # 支付状态
    PAYMENT_UNPAID = "unpaid"
    PAYMENT_PAID = "paid"
    PAYMENT_FAILED = "failed"

    PAYMENT_STATUS_CHOICES = [
        (PAYMENT_UNPAID, "待支付"),
        (PAYMENT_PAID, "已支付"),
        (PAYMENT_FAILED, "支付失败"),
    ]

    order_no = models.CharField(
        max_length=32,
        unique=True,
        editable=False,
        verbose_name="订单编号"
    )

    checkout_token = models.UUIDField(
        null=True,
        blank=True,
        unique=True,
        verbose_name="结算提交令牌"
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders",
        verbose_name="下单用户"
    )
    receiver_name = models.CharField(
        max_length=100,
        verbose_name="收货人"
    )
    phone = models.CharField(
        max_length=20,
        verbose_name="收货手机号"
    )
    address = models.TextField(verbose_name="收货地址")
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name="订单总金额"
    )

    # 订单状态
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        verbose_name="订单状态"
    )

    # 支付状态
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default=PAYMENT_UNPAID,
        verbose_name="支付状态"
    )

    # 支付时间
    paid_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="支付时间"
    )

    # 物流信息
    shipping_company = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="物流公司"
    )
    tracking_number = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="物流单号"
    )
    shipped_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="发货时间"
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="完成时间"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="下单时间"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="更新时间"
    )

    class Meta:
        verbose_name = "订单"
        verbose_name_plural = "订单"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.order_no:
            self.order_no = uuid.uuid4().hex
        super().save(*args, **kwargs)

    def __str__(self):
        return self.order_no


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="所属订单"
    )
    book = models.ForeignKey(
        Book,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
        verbose_name="对应图书"
    )
    book_title = models.CharField(
        max_length=200,
        verbose_name="图书名称"
    )
    book_author = models.CharField(
        max_length=100,
        verbose_name="作者"
    )
    book_isbn = models.CharField(
        max_length=20,
        verbose_name="ISBN"
    )
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="成交单价"
    )
    quantity = models.PositiveIntegerField(
        verbose_name="购买数量"
    )
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="商品小计"
    )

    class Meta:
        verbose_name = "订单明细"
        verbose_name_plural = "订单明细"

    def __str__(self):
        return f"{self.book_title} x {self.quantity}"


class BookReview(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="book_reviews",
        verbose_name="评价用户"
    )

    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="评价图书"
    )

    order_item = models.ForeignKey(
        OrderItem,
        on_delete=models.PROTECT,
        related_name="reviews",
        verbose_name="购买记录"
    )

    rating = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ],
        verbose_name="评分"
    )

    content = models.TextField(
        verbose_name="评价内容"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="评价时间"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="更新时间"
    )

    class Meta:
        verbose_name = "图书评价"
        verbose_name_plural = "图书评价"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "order_item"],
                name="unique_user_order_item_review"
            )
        ]

    def __str__(self):
        return f"{self.user.username} 对《{self.book.title}》的评价"



class UserNotification(models.Model):
    TYPE_ORDER_SHIPPED = 'order_shipped'

    TYPE_CHOICES = [
        (TYPE_ORDER_SHIPPED, '订单发货通知'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='接收用户'
    )

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='关联订单'
    )

    notification_type = models.CharField(
        max_length=50,
        choices=TYPE_CHOICES,
        verbose_name='消息类型'
    )

    title = models.CharField(
        max_length=200,
        verbose_name='消息标题'
    )

    content = models.TextField(
        verbose_name='消息内容'
    )

    is_read = models.BooleanField(
        default=False,
        verbose_name='是否已读'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='通知时间'
    )

    class Meta:
        verbose_name = '用户消息'
        verbose_name_plural = '用户消息'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'order', 'notification_type'],
                name='unique_user_order_notification'
            )
        ]

    def __str__(self):
        return f'{self.user.username} - {self.title}'
