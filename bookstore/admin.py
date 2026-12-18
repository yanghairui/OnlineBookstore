from django.urls import path
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils.html import format_html
from django.db.models import Count, Sum, Avg, F
from django.contrib import admin
from .models import Book, Order, OrderItem, BookReview, UserNotification
import secrets
from django import forms
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib import messages
from django.db import models
from django.db import transaction
from datetime import timedelta
from django.db.models.functions import TruncDate

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'title',
        'author',
        'category',
        'isbn',
        'price',
        'stock',
        'created_at',
    )

    search_fields = ('title', 'author', 'isbn')
    list_filter = ('category',)
    ordering = ('-created_at',)


@admin.register(BookReview)
class BookReviewAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'book',
        'rating',
        'content_preview',
        'created_at',
        'updated_at',
    )

    search_fields = (
        'user__username',
        'book__title',
        'content',
    )

    list_filter = (
        'rating',
        'created_at',
    )

    ordering = ('-created_at',)

    readonly_fields = (
        'user',
        'book',
        'order_item',
        'rating',
        'content',
        'created_at',
        'updated_at',
    )

    def content_preview(self, obj):
        return obj.content[:40] + ('...' if len(obj.content) > 40 else '')

    content_preview.short_description = '评价内容'


# 订单明细：嵌入订单详情页面
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0

    readonly_fields = (
        'book_title',
        'book_author',
        'book_isbn',
        'unit_price',
        'quantity',
        'subtotal',
    )

    can_delete = False


class OrderAdminForm(forms.ModelForm):

    class Meta:
        model = Order
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if not self.instance.shipping_company:
            self.initial['shipping_company'] = '顺丰'

        if not self.instance.tracking_number:
            self.initial['tracking_number'] = ''.join(
                secrets.choice('0123456789')
                for _ in range(12)
            )

    def clean(self):
        cleaned_data = super().clean()
        new_status = cleaned_data.get('status')

        if not self.instance.pk or not new_status:
            return cleaned_data

        old_order = Order.objects.get(pk=self.instance.pk)
        old_status = old_order.status

        if old_status == new_status:
            return cleaned_data

        allowed_transitions = {
            Order.STATUS_PENDING: [
                Order.STATUS_SHIPPED,
                Order.STATUS_CANCELLED,
            ],

            # 已发货订单只能由买家确认收货后变成已完成
            Order.STATUS_SHIPPED: [],

            Order.STATUS_COMPLETED: [],
            Order.STATUS_CANCELLED: [],
        }

        allowed_statuses = allowed_transitions.get(
            old_status, []
        )

        if new_status not in allowed_statuses:
            raise ValidationError(
                '不允许进行此订单状态变更，请按照订单状态流转规则操作。'
            )

        # 未支付订单不允许发货
        if (
            new_status == Order.STATUS_SHIPPED
            and old_order.payment_status != Order.PAYMENT_PAID
        ):
            raise ValidationError(
                '该订单尚未支付成功，不能发货。'
            )

        # 暂未实现退款，因此已支付订单不能直接取消
        if (
            new_status == Order.STATUS_CANCELLED
            and old_order.payment_status == Order.PAYMENT_PAID
        ):
            raise ValidationError(
                '该订单已经支付，暂不支持直接取消。请先实现退款流程。'
            )

        return cleaned_data


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    form = OrderAdminForm

    fieldsets = (
        ('订单基本信息', {
            'fields': (
                'order_no',
                'user',
                'total_amount',
                'created_at',
                'updated_at',
            )
        }),
        ('收货信息', {
            'fields': (
                'receiver_name',
                'phone',
                'address',
            )
        }),
        ('支付信息', {
            'fields': (
                'payment_status',
                'paid_at',
            )
        }),
        ('订单状态管理', {
            'fields': (
                'status',
            )
        }),
        ('物流信息管理', {
            'fields': (
                'shipping_company',
                'tracking_number',
                'shipped_at',
                'completed_at',
            )
        }),
    )

    list_display = (
        'id',
        'order_no',
        'user',
        'receiver_name',
        'total_amount',
        'payment_status',
        'status',
        'shipping_company',
        'tracking_number',
        'ship_action',
        'shipped_at',
        'created_at',
    )

    list_display_links = ('order_no',)

    search_fields = (
        'order_no',
        'user__username',
        'receiver_name',
        'phone',
    )

    list_filter = (
        'payment_status',
        'status',
        'created_at',
    )

    ordering = ('-created_at',)

    readonly_fields = (
        'order_no',
        'created_at',
        'updated_at',
        'payment_status',
        'paid_at',
        'shipped_at',
        'completed_at',
    )

    inlines = [OrderItemInline]

    def ship_action(self, obj):
        if (
            obj.status == Order.STATUS_PENDING
            and obj.payment_status == Order.PAYMENT_PAID
        ):
            url = reverse(
                'admin:bookstore_order_change',
                args=[obj.pk]
            )
            return format_html(
                '<a class="button" href="{}">立即处理</a>',
                url
            )

        if obj.status == Order.STATUS_PENDING:
            return '等待付款'

        if obj.status == Order.STATUS_SHIPPED:
            return '已发货'

        return '—'

    ship_action.short_description = '订单操作'

    def get_urls(self):
        urls = super().get_urls()

        custom_urls = [
            path(
                'clear-unpaid/',
                self.admin_site.admin_view(
                    self.clear_unpaid_orders
                ),
                name='bookstore_order_clear_unpaid',
            ),
        ]

        return custom_urls + urls

    def clear_unpaid_orders(self, request):
        if request.method != 'POST':
            return redirect('admin:bookstore_order_changelist')

        cleared_count = 0

        with transaction.atomic():
            orders = Order.objects.select_for_update().filter(
                status=Order.STATUS_PENDING,
                payment_status=Order.PAYMENT_UNPAID,
            )

            for order in orders:
                order_items = OrderItem.objects.filter(
                    order_id=order.pk
                ).only('book_id', 'quantity')

                for item in order_items:
                    if item.book_id:
                        Book.objects.filter(
                            pk=item.book_id
                        ).update(
                            stock=F('stock') + item.quantity
                        )

                order.status = Order.STATUS_CANCELLED
                order.updated_at = timezone.now()
                order.save(update_fields=['status', 'updated_at'])

                cleared_count += 1

        messages.success(
            request,
            f'清理完成！共取消 {cleared_count} 个未付款订单，商品库存已恢复。'
        )

        return redirect('admin:bookstore_order_changelist')
    
    def message_user(
        self,
        request,
        message,
        level=messages.INFO,
        extra_tags='',
        fail_silently=False,
    ):
        if (
            isinstance(message, str)
            and 'was added successfully' in message
        ) or (
            isinstance(message, str)
            and 'was changed successfully' in message
        ):
            return

        super().message_user(
            request,
            message,
            level=level,
            extra_tags=extra_tags,
            fail_silently=fail_silently,
        )


    def save_model(self, request, obj, form, change):
        old_status = None
        old_payment_status = None

        if change:
            old_order = Order.objects.get(pk=obj.pk)
            old_status = old_order.status
            old_payment_status = old_order.payment_status

        # 点击详情页的确认发货按钮
        if '_ship_order' in request.POST:
            if (
                old_status != Order.STATUS_PENDING
                or old_payment_status != Order.PAYMENT_PAID
            ):
                messages.error(
                    request,
                    '该订单不是已付款的待处理订单，不能发货。'
                )
                obj.status = old_status
            else:
                obj.status = Order.STATUS_SHIPPED

        # 发货或完成状态下，自动补齐物流信息
        if obj.status in (
            Order.STATUS_SHIPPED,
            Order.STATUS_COMPLETED,
        ):
            if not obj.shipping_company:
                obj.shipping_company = '顺丰'

            if not obj.tracking_number:
                obj.tracking_number = ''.join(
                    secrets.choice('0123456789')
                    for _ in range(12)
                )

            if not obj.shipped_at:
                obj.shipped_at = timezone.now()

        # 首次完成时自动记录完成时间
        if (
            obj.status == Order.STATUS_COMPLETED
            and old_status != Order.STATUS_COMPLETED
            and not obj.completed_at
        ):
            obj.completed_at = timezone.now()

        with transaction.atomic():

            # 取消未付款订单时恢复库存
            should_restore_stock = (
                change
                and old_status == Order.STATUS_PENDING
                and obj.status == Order.STATUS_CANCELLED
                and old_payment_status == Order.PAYMENT_UNPAID
            )

            if should_restore_stock:
                order_items = OrderItem.objects.filter(
                    order_id=obj.pk
                ).only('book_id', 'quantity')

                for item in order_items:
                    if item.book_id:
                        Book.objects.filter(
                            pk=item.book_id
                        ).update(
                            stock=F('stock') + item.quantity
                        )

            super().save_model(request, obj, form, change)

            # 首次发货时创建站内通知
            if (
                obj.status == Order.STATUS_SHIPPED
                and old_status != Order.STATUS_SHIPPED
            ):
                order_items = list(
                    obj.items.all().values_list(
                        'book_title',
                        'quantity'
                    )
                )

                if len(order_items) == 1:
                    name, quantity = order_items[0]
                    summary = f'{name} × {quantity}'

                elif order_items:
                    summary = '、'.join(
                        item[0] for item in order_items[:2]
                    )

                    if len(order_items) > 2:
                        summary += f'等 {len(order_items)} 种商品'

                else:
                    summary = '订单商品'

                UserNotification.objects.get_or_create(
                    user=obj.user,
                    order=obj,
                    notification_type=UserNotification.TYPE_ORDER_SHIPPED,
                    defaults={
                        'title': '您的订单已发货',
                        'content': (
                            f'您的订单已发货！商品：{summary}。'
                            f'物流公司：{obj.shipping_company}，'
                            f'物流单号：{obj.tracking_number}。'
                        ),
                    }
                )

        if (
            obj.status == Order.STATUS_SHIPPED
            and old_status != Order.STATUS_SHIPPED
        ):
            messages.success(
                request,
                '订单已成功发货，物流信息和站内通知已生成。'
            )

        elif (
            obj.status == Order.STATUS_COMPLETED
            and old_status != Order.STATUS_COMPLETED
        ):
            messages.success(
                request,
                '订单已成功完成，完成时间已记录。'
            )

        elif (
            obj.status == Order.STATUS_CANCELLED
            and old_status != Order.STATUS_CANCELLED
        ):
            if should_restore_stock:
                messages.success(
                    request,
                    '订单已成功取消，商品库存已自动恢复。'
                )
            else:
                messages.success(
                    request,
                    '订单已成功取消。'
                )

        elif '_ship_order' not in request.POST:
            messages.success(
                request,
                '订单信息已成功保存。'
            )


    def changelist_view(self, request, extra_context=None):
        query_params = request.GET.copy()

        try:
            sales_period = int(query_params.get('sales_period', 7))
        except (TypeError, ValueError):
            sales_period = 7

        if sales_period not in (7, 30, 90):
            sales_period = 7

        query_params.pop('sales_period', None)
        request.GET = query_params

        extra_context = extra_context or {}

        extra_context['clear_unpaid_url'] = reverse(
            'admin:bookstore_order_clear_unpaid'
        )

        stats = Order.objects.aggregate(
            total_orders=Count('id'),
            total_sales=Sum(
                'total_amount',
                filter=models.Q(status=Order.STATUS_COMPLETED)
            ),
        )

        extra_context['order_stats'] = {
            'total_orders': stats['total_orders'] or 0,
            'total_sales': stats['total_sales'] or 0,
            'pending_orders': Order.objects.filter(
                status=Order.STATUS_PENDING
            ).count(),
            'shipped_orders': Order.objects.filter(
                status=Order.STATUS_SHIPPED
            ).count(),
            'completed_orders': Order.objects.filter(
                status=Order.STATUS_COMPLETED
            ).count(),
            'cancelled_orders': Order.objects.filter(
                status=Order.STATUS_CANCELLED
            ).count(),
        }

        today = timezone.localdate()

        today_sales = Order.objects.filter(
            status=Order.STATUS_COMPLETED,
            completed_at__date=today,
        ).aggregate(
            total=Sum('total_amount')
        )['total'] or 0

        month_sales = Order.objects.filter(
            status=Order.STATUS_COMPLETED,
            completed_at__year=today.year,
            completed_at__month=today.month,
        ).aggregate(
            total=Sum('total_amount')
        )['total'] or 0

        average_order_amount = Order.objects.filter(
            status=Order.STATUS_COMPLETED,
        ).aggregate(
            average=Avg('total_amount')
        )['average'] or 0

        extra_context['business_stats'] = {
            'today_sales': today_sales,
            'month_sales': month_sales,
            'average_order_amount': average_order_amount,
        }

        start_date = today - timedelta(days=sales_period - 1)

        daily_sales = Order.objects.filter(
            status=Order.STATUS_COMPLETED,
            completed_at__date__gte=start_date,
            completed_at__date__lte=today,
        ).annotate(
            day=TruncDate('completed_at')
        ).values(
            'day'
        ).annotate(
            total=Sum('total_amount')
        ).order_by('day')

        sales_dict = {
            item['day']: item['total']
            for item in daily_sales
        }

        sales_trend = []

        for i in range(sales_period):
            current_day = start_date + timedelta(days=i)
            amount = sales_dict.get(current_day, 0)

            sales_trend.append({
                'date': current_day.strftime('%m-%d'),
                'amount': float(amount),
            })

        extra_context['sales_trend'] = sales_trend
        extra_context['sales_period'] = sales_period

        book_sales_ranking = (
            OrderItem.objects.filter(
                order__status=Order.STATUS_COMPLETED
            )
            .values('book_title')
            .annotate(
                total_quantity=Sum('quantity'),
                total_sales=Sum('subtotal'),
            )
            .order_by('-total_quantity')[:10]
        )

        extra_context['book_sales_ranking'] = book_sales_ranking

        max_sales = max(
            (item['amount'] for item in sales_trend),
            default=0
        )

        for item in sales_trend:
            if max_sales > 0:
                item['percent'] = max(
                    item['amount'] / max_sales * 100,
                    3 if item['amount'] > 0 else 0
                )
            else:
                item['percent'] = 0

        return super().changelist_view(
            request,
            extra_context=extra_context
        )


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'order',
        'book_title',
        'book_author',
        'quantity',
        'unit_price',
        'subtotal',
    )

    search_fields = (
        'book_title',
        'book_author',
        'book_isbn',
        'order__order_no',
    )

    list_filter = ('order__created_at',)
