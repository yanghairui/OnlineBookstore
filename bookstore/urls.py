
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('profile/', views.profile, name='profile'),

    path('my-orders/', views.my_orders, name='my_orders'),
    path('my-orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('my-orders/<int:order_id>/cancel/', views.cancel_order, name='cancel_order'),

    path('my-orders/<int:order_id>/payment/', views.payment, name='payment'),
    path('my-orders/<int:order_id>/process-payment/', views.process_payment, name='process_payment'),

    path('book/<int:book_id>/', views.book_detail, name='book_detail'),

    path('cart/', views.cart, name='cart'),
    path('cart/add/<int:book_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:book_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/update/<int:book_id>/', views.update_cart_quantity, name='update_cart_quantity'),

    path('checkout/', views.checkout, name='checkout'),
    path('place-order/', views.place_order, name='place_order'),


    path(
        'my-orders/<int:order_id>/confirm-receipt/',
        views.confirm_receipt,
        name='confirm_receipt'
    ),

    path(
        'review/submit/<int:order_item_id>/',
        views.submit_review,
        name='submit_review'
    ),
    path(
        'review/edit/<int:review_id>/',
        views.edit_review,
        name='edit_review'
    ),
    path(
        'review/delete/<int:review_id>/',
        views.delete_review,
        name='delete_review'
    ),
    path(
        'my-reviews/',
        views.my_reviews,
        name='my_reviews'
    ),

    path('notifications/', views.notification_list, name='notification_list'),
    path(
        'notifications/<int:notification_id>/',
        views.open_notification,
        name='open_notification'
    ),
]
