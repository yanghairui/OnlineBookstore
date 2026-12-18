
from django.db.models import Sum
from .models import CartItem, UserNotification


def cart_count(request):
    """
    为所有页面提供当前登录用户的数据库购物车商品总数量。
    """
    if not request.user.is_authenticated:
        return {'cart_count': 0}

    total = CartItem.objects.filter(
        cart__user=request.user
    ).aggregate(
        total_quantity=Sum('quantity')
    )['total_quantity']

    return {
        'cart_count': total or 0
    }


def unread_notification_count(request):
    """
    为所有页面提供当前登录用户的消息未读数量。
    """
    if not request.user.is_authenticated:
        return {'unread_notification_count': 0}

    count = UserNotification.objects.filter(
        user=request.user,
        is_read=False
    ).count()

    return {
        'unread_notification_count': count
    }
