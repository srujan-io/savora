
from app.adapters.base import BasePlatformAdapter
from app.adapters.blinkit import BlinkitAdapter
from app.adapters.instamart import InstamartAdapter
from app.adapters.zepto import ZeptoAdapter
from app.adapters.amazon_now import AmazonNowAdapter
from app.adapters.bbnow import BBNowAdapter


def get_platform_adapters() -> list[BasePlatformAdapter]:
    return [
        BlinkitAdapter(),
        InstamartAdapter(),
        ZeptoAdapter(),
        AmazonNowAdapter(),
        BBNowAdapter(),
    ]
