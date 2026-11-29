from .models import Order

def cart_count(request):
    if not request.session.session_key:
        request.session.create()

    session_key = request.session.session_key

    count = Order.objects.filter(session_key=session_key, status=Order.STATUS_CART).count()

    return {'cart_count': count}
