from business.utils import get_user_business


def user_business(request):
    return {"user_business": get_user_business(request)}
