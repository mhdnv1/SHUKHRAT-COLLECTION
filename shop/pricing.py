from decimal import Decimal, ROUND_CEILING


def calculate_price(purchase, delivery, promotion, commission, multiplier):
    cost=Decimal(purchase)+Decimal(delivery)+Decimal(promotion)
    rate=Decimal(commission)/Decimal('100')
    if cost<0 or not 0<=rate<1 or Decimal(multiplier)<0:
        raise ValueError('Некорректные параметры расчёта')
    target=cost+Decimal(purchase)*Decimal(multiplier)
    price=(target/(1-rate)).quantize(Decimal('1'),rounding=ROUND_CEILING)
    fee=(price*rate).quantize(Decimal('0.01'))
    return {'cost':cost,'price':price,'commission':fee,'profit':price-fee-cost}


def old_price_for_discount(price):
    if price is None or Decimal(price)<=0:return None
    return (Decimal(price)/Decimal('0.82')).quantize(Decimal('0.01'),rounding=ROUND_CEILING)
