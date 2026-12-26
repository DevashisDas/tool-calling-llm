from typing import TypedDict

class Order(TypedDict):
    product:str
    status:str
    delivery_date:str

ORDERS:dict[str,Order]={
    "A123": {
        "product": "Laptop",
        "status": "Shipped",
        "delivery_date": "2026-12-25"
    },
    "A124": {
        "product": "Headphones",
        "status": "Processing",
        "delivery_date": "Not available"
    },
    "A125": {
        "product": "Keyboard",
        "status": "Delivered",
        "delivery_date": "2026-12-20"
    },
    "A126": {
        "product": "Mouse",
        "status": "Out for delivery",
        "delivery_date": "2026-12-23"
    },
    "A127": {
        "product": "Monitor",
        "status": "Shipped",
        "delivery_date": "2026-12-26"
    },
    "A128": {
        "product": "USB Cable",
        "status": "Processing",
        "delivery_date": "Not available"
    }
}